import { serveStatic } from '@hono/node-server/serve-static';
import {
  ContactRequestSchema,
  CreateReportRequestSchema,
  PetTypeSchema,
  SearchPetsRequestSchema,
  type CreateReportResponse,
  type HealthResponse,
  type SearchPetsResponse,
} from '@findmypet/shared';
import { Hono } from 'hono';
import { cors } from 'hono/cors';
import fs from 'node:fs/promises';
import path from 'node:path';
import type { BffConfig } from './config.js';
import type { PetRepository } from './db/repository.js';
import type { MlClient, MlUploadFile } from './services/mlClient.js';
import type { StorageService } from './services/storage.js';

const MAX_FILES_PER_ANALYZE = 5;
const MAX_FILE_BYTES = 10 * 1024 * 1024;
const SAFE_FILENAME_RE = /^[a-zA-Z0-9._-]+$/;

function decodeBase64Payload(b64: string): Buffer {
  const raw = b64.includes(',') ? b64.split(',', 2)[1] : b64;
  return Buffer.from(raw, 'base64');
}

function isAllowedImageFile(file: File): boolean {
  if (file.type && file.type.startsWith('image/')) return true;
  return /\.(jpe?g|png|webp|bmp|heic|heif)$/i.test(file.name);
}

export interface AppDependencies {
  repo: PetRepository;
  storage: StorageService;
  mlClient: MlClient;
  config: BffConfig;
}

export function createApp({ repo, storage, mlClient, config }: AppDependencies): Hono {
  const app = new Hono();

  app.use(
    '/api/*',
    cors({
      origin: (origin) => {
        if (!origin) return config.corsOrigins[0] ?? '*';
        if (config.corsOrigins.includes('*') || config.corsOrigins.includes(origin)) {
          return origin;
        }
        return '';
      },
      allowMethods: ['GET', 'POST', 'DELETE', 'OPTIONS'],
      allowHeaders: ['Content-Type', 'Authorization'],
    })
  );

  app.onError((err, c) => {
    console.error('[BFF Error]', err);
    return c.json(
      {
        error: err instanceof Error ? err.message : 'Internal server error',
      },
      500
    );
  });

  app.get('/api/health', async (c) => {
    const ml = await mlClient.health();
    const reportCount = repo.countReports();
    const status: HealthResponse['status'] = ml.ok ? 'ok' : 'degraded';

    const payload: HealthResponse = {
      status,
      bff: {
        ok: true,
        reportCount,
        storageMode: storage.mode,
      },
      ml,
    };

    return c.json(payload, ml.ok ? 200 : 503);
  });

  app.post('/api/pets/analyze', async (c) => {
    const body = await c.req.parseBody({ all: true });
    const rawPetType = typeof body.petType === 'string' ? body.petType : body.pet_type;
    const petTypeResult = PetTypeSchema.safeParse(rawPetType);

    if (!petTypeResult.success) {
      return c.json({ error: 'Invalid or missing petType (expected "cat" or "dog")' }, 400);
    }

    const rawFiles = body.files ?? body.file;
    const fileCandidates = Array.isArray(rawFiles) ? rawFiles : rawFiles ? [rawFiles] : [];
    const files = fileCandidates.filter((item): item is File => item instanceof File);

    if (files.length === 0) {
      return c.json({ error: 'At least one image file is required' }, 400);
    }
    if (files.length > MAX_FILES_PER_ANALYZE) {
      return c.json({ error: `Maximum ${MAX_FILES_PER_ANALYZE} files allowed per request` }, 400);
    }

    const uploadFiles: MlUploadFile[] = [];
    for (const file of files) {
      if (!isAllowedImageFile(file)) {
        return c.json({ error: `Unsupported file type for "${file.name}"` }, 400);
      }
      if (file.size > MAX_FILE_BYTES) {
        return c.json({ error: `File "${file.name}" exceeds 10MB limit` }, 400);
      }
      const arrayBuf = await file.arrayBuffer();
      uploadFiles.push({
        buffer: Buffer.from(arrayBuf),
        filename: file.name || 'upload.jpg',
        contentType: file.type || 'image/jpeg',
      });
    }

    try {
      const analyzed = await mlClient.detectAndAlign(uploadFiles, petTypeResult.data);
      return c.json(analyzed, 200);
    } catch (error) {
      return c.json(
        { error: error instanceof Error ? error.message : 'ML analysis failed' },
        502
      );
    }
  });

  app.post('/api/pets/search', async (c) => {
    const json = await c.req.json().catch(() => null);
    const parsed = SearchPetsRequestSchema.safeParse(json);
    if (!parsed.success) {
      return c.json(
        { error: 'Validation failed', details: parsed.error.flatten() },
        400
      );
    }

    const req = parsed.data;
    let embedded;
    try {
      embedded = await mlClient.embed(req.images, req.petType);
    } catch (error) {
      return c.json(
        { error: error instanceof Error ? error.message : 'Failed to compute embeddings' },
        502
      );
    }

    const matches = repo.searchMatches({
      petType: req.petType,
      queryImages: embedded.images,
      prototype: embedded.prototype,
      statusFilter: req.statusFilter,
      threshold: req.threshold,
      limit: req.limit,
      coordinates: req.coordinates,
    });

    const response: SearchPetsResponse = {
      matches,
      embedderBackend: embedded.backend,
    };
    return c.json(response, 200);
  });

  app.post('/api/pets/reports', async (c) => {
    const json = await c.req.json().catch(() => null);
    const parsed = CreateReportRequestSchema.safeParse(json);
    if (!parsed.success) {
      return c.json(
        { error: 'Validation failed', details: parsed.error.flatten() },
        400
      );
    }

    const req = parsed.data;
    let embedded;
    try {
      embedded = await mlClient.embed(req.images, req.petType);
    } catch (error) {
      return c.json(
        { error: error instanceof Error ? error.message : 'Failed to compute embeddings' },
        502
      );
    }

    // Match against opposite status BEFORE saving the new report
    const oppositeStatus = req.status === 'lost' ? 'found' : 'lost';
    const matchThreshold = req.status === 'found' ? 0.45 : 0.35;
    const matches = repo.searchMatches({
      petType: req.petType,
      queryImages: embedded.images,
      prototype: embedded.prototype,
      statusFilter: oppositeStatus,
      threshold: matchThreshold,
      limit: 10,
      coordinates: req.coordinates,
    });

    // Persist aligned image (or body fallback) to R2 or local uploads
    const imageUrls = await Promise.all(
      req.images.map((img) => {
        const b64 = img.alignedBase64 || img.bodyBase64;
        const buf = decodeBase64Payload(b64);
        return storage.saveJpeg(buf, req.status);
      })
    );

    const { reportId } = repo.createReport({
      petType: req.petType,
      status: req.status,
      petName: req.petName,
      description: req.description,
      location: req.location,
      coordinates: req.coordinates,
      contactEmail: req.contactEmail,
      contactPhone: req.contactPhone,
      additionalInfo: req.additionalInfo,
      prototype: embedded.prototype,
      images: req.images.map((img, idx) => ({
        imageUrl: imageUrls[idx],
        hasFace: img.hasFace,
        faceEmbedding: embedded.images[idx]?.face,
        bodyEmbedding: embedded.images[idx]?.body,
      })),
    });

    const response: CreateReportResponse = {
      reportId,
      imageUrls,
      matches,
    };
    return c.json(response, 201);
  });

  app.get('/api/pets/reports', (c) => {
    const petTypeParam = c.req.query('petType');
    const statusParam = c.req.query('status');
    const limitParam = c.req.query('limit');

    const petType = petTypeParam ? PetTypeSchema.safeParse(petTypeParam) : null;
    if (petType && !petType.success) {
      return c.json({ error: 'Invalid petType filter' }, 400);
    }
    if (statusParam && statusParam !== 'lost' && statusParam !== 'found') {
      return c.json({ error: 'Invalid status filter' }, 400);
    }

    const reports = repo.listReports({
      petType: petType?.data,
      status: statusParam as 'lost' | 'found' | undefined,
      limit: limitParam ? Number(limitParam) : 50,
    });
    return c.json({ reports }, 200);
  });

  app.delete('/api/pets/reports/:id', (c) => {
    const id = c.req.param('id');
    const deleted = repo.deleteReport(id);
    if (!deleted) {
      return c.json({ error: 'Report not found' }, 404);
    }
    return c.json({ deleted: true, reportId: id }, 200);
  });

  app.post('/api/contact', (c) => {
    return c.req
      .json()
      .catch(() => null)
      .then((json) => {
        const parsed = ContactRequestSchema.safeParse(json);
        if (!parsed.success) {
          return c.json(
            { error: 'Validation failed', details: parsed.error.flatten() },
            400
          );
        }
        const saved = repo.createContactMessage(parsed.data);
        return c.json(
          {
            id: saved.id,
            createdAt: saved.createdAt,
            message: 'Message received. Thank you for contacting FindMyPet.ai!',
          },
          201
        );
      });
  });

  app.get('/uploads/:filename', async (c) => {
    const filename = c.req.param('filename');
    if (!SAFE_FILENAME_RE.test(filename)) {
      return c.json({ error: 'Invalid filename' }, 400);
    }
    const baseDir = path.resolve(config.localUploadDir);
    const resolved = path.resolve(baseDir, filename);
    if (!resolved.startsWith(baseDir + path.sep)) {
      return c.json({ error: 'Forbidden' }, 403);
    }

    try {
      const data = await fs.readFile(resolved);
      return new Response(new Uint8Array(data), {
        status: 200,
        headers: {
          'Content-Type': 'image/jpeg',
          'Cache-Control': 'public, max-age=31536000, immutable',
        },
      });
    } catch {
      return c.json({ error: 'File not found' }, 404);
    }
  });

  if (config.serveStatic) {
    const relativeRoot = path.relative(process.cwd(), config.staticDir) || '.';
    app.use('/*', serveStatic({ root: relativeRoot }));
    app.get('*', serveStatic({ path: path.join(relativeRoot, 'index.html') }));
  }

  return app;
}
