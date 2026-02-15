import { l2Normalize, type AnalyzeResponse, type EmbedResponse } from '@findmypet/shared';
import fs from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { afterEach, beforeEach, describe, expect, it } from 'vitest';
import { createApp } from '../app.js';
import type { BffConfig } from '../config.js';
import { PetRepository } from '../db/repository.js';
import type { MlClient, MlHealthStatus } from '../services/mlClient.js';
import { LocalStorageService } from '../services/storage.js';

const TINY_JPEG_B64 = Buffer.from([0xff, 0xd8, 0xff, 0xd9]).toString('base64');

class MockMlClient implements MlClient {
  public healthy = true;

  async health(): Promise<MlHealthStatus> {
    return this.healthy
      ? { ok: true, backend: 'hybrid:petface+dinov3', device: 'cpu' }
      : { ok: false, error: 'ML down' };
  }

  async detectAndAlign(): Promise<AnalyzeResponse> {
    return {
      candidates: [
        {
          id: 'cand-1',
          imageIndex: 0,
          faceIndex: 0,
          hasFace: true,
          confidence: 0.94,
          bbox: [10, 10, 100, 100],
          landmarks: [30, 40, 70, 40, 50, 60, 40, 80, 60, 80],
          croppedBase64: TINY_JPEG_B64,
          alignedBase64: TINY_JPEG_B64,
          bodyBase64: TINY_JPEG_B64,
        },
      ],
      warnings: [],
    };
  }

  async embed(images: Array<{ bodyBase64: string; hasFace: boolean }>): Promise<EmbedResponse> {
    const vectors = images.map((img) => {
      // Deterministic embedding derived from decoded content marker
      const decoded = Buffer.from(img.bodyBase64, 'base64').toString('utf8');
      const marker = decoded.startsWith('A') ? [0.98, 0.2, 0, 0] : [0.1, 0.99, 0, 0];
      const norm = l2Normalize(marker);
      return {
        face: img.hasFace ? norm : undefined,
        body: norm,
      };
    });

    const faceProto = vectors.find((v) => v.face)?.face;
    const bodyProto = vectors[0]?.body;

    return {
      backend: 'hybrid:petface+dinov3',
      images: vectors,
      prototype: {
        face: faceProto,
        body: bodyProto,
      },
    };
  }
}

describe('FindMyPet BFF API', () => {
  let tmpDir: string;
  let repo: PetRepository;
  let mlClient: MockMlClient;
  let app: ReturnType<typeof createApp>;

  beforeEach(async () => {
    tmpDir = await fs.mkdtemp(path.join(os.tmpdir(), 'fmp-bff-test-'));
    const uploadDir = path.join(tmpDir, 'uploads');
    const config: BffConfig = {
      port: 3001,
      mlServiceUrl: 'http://127.0.0.1:8001',
      mlTimeoutMs: 5000,
      databasePath: path.join(tmpDir, 'test.sqlite'),
      localUploadDir: uploadDir,
      publicBaseUrl: 'http://localhost:3001',
      corsOrigins: ['http://localhost:5173'],
      serveStatic: false,
      staticDir: path.join(tmpDir, 'dist'),
      r2: null,
    };
    repo = new PetRepository(config.databasePath);
    mlClient = new MockMlClient();
    app = createApp({
      repo,
      storage: new LocalStorageService(uploadDir),
      mlClient,
      config,
    });
  });

  afterEach(async () => {
    repo.close();
    await fs.rm(tmpDir, { recursive: true, force: true });
  });

  it('GET /api/health reports bff and ml status', async () => {
    const res = await app.request('/api/health');
    expect(res.status).toBe(200);
    const body = await res.json();
    expect(body.status).toBe('ok');
    expect(body.bff.storageMode).toBe('local');
    expect(body.ml.backend).toBe('hybrid:petface+dinov3');

    mlClient.healthy = false;
    const degraded = await app.request('/api/health');
    expect(degraded.status).toBe(503);
  });

  it('POST /api/pets/analyze validates uploads and forwards to ML service', async () => {
    const badRes = await app.request('/api/pets/analyze', {
      method: 'POST',
      body: new FormData(),
    });
    expect(badRes.status).toBe(400);

    const form = new FormData();
    form.append('petType', 'cat');
    form.append('files', new File([new Uint8Array([1, 2, 3])], 'cat.jpg', { type: 'image/jpeg' }));

    const okRes = await app.request('/api/pets/analyze', {
      method: 'POST',
      body: form,
    });
    expect(okRes.status).toBe(200);
    const data = await okRes.json();
    expect(data.candidates).toHaveLength(1);
    expect(data.candidates[0].hasFace).toBe(true);
  });

  it('persists both lost and found reports and cross-matches them with geo & hybrid scores', async () => {
    const petACharB64 = Buffer.from('A-pet-image').toString('base64');
    const petBCharB64 = Buffer.from('B-different-pet').toString('base64');

    // 1. Report a LOST cat (Pet A) in Manchester
    const lostRes = await app.request('/api/pets/reports', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        petType: 'cat',
        status: 'lost',
        petName: 'Whiskers',
        description: 'Grey tabby',
        location: 'Manchester, UK',
        coordinates: { latitude: 53.4808, longitude: -2.2426 },
        contactEmail: 'owner@example.com',
        additionalInfo: { microchip: true, collar: false, injuries: false },
        images: [{ alignedBase64: petACharB64, bodyBase64: petACharB64, hasFace: true }],
      }),
    });
    expect(lostRes.status).toBe(201);
    const lostBody = await lostRes.json();
    expect(lostBody.reportId).toBeTruthy();
    expect(lostBody.imageUrls[0]).toMatch(/^\/uploads\/.+\.jpg$/);
    expect(lostBody.matches).toEqual([]);

    // Verify uploaded file is actually served back via GET /uploads/:filename
    const uploadedRes = await app.request(lostBody.imageUrls[0]);
    expect(uploadedRes.status).toBe(200);
    expect(uploadedRes.headers.get('content-type')).toBe('image/jpeg');

    // 2. Report a FOUND cat matching Pet A nearby -> must persist AND match Whiskers!
    const foundRes = await app.request('/api/pets/reports', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        petType: 'cat',
        status: 'found',
        description: 'Friendly grey tabby found near park',
        location: 'Salford, UK',
        coordinates: { latitude: 53.4875, longitude: -2.2901 },
        contactEmail: 'finder@example.com',
        additionalInfo: { microchip: false, collar: false, injuries: false },
        images: [{ alignedBase64: petACharB64, bodyBase64: petACharB64, hasFace: true }],
      }),
    });
    expect(foundRes.status).toBe(201);
    const foundBody = await foundRes.json();
    expect(foundBody.matches).toHaveLength(1);
    expect(foundBody.matches[0].petName).toBe('Whiskers');
    expect(foundBody.matches[0].status).toBe('lost');
    expect(foundBody.matches[0].bestSimilarity).toBeGreaterThan(0.95);
    expect(foundBody.matches[0].faceSimilarity).toBeGreaterThan(0.95);
    expect(foundBody.matches[0].bodySimilarity).toBeGreaterThan(0.95);
    expect(foundBody.matches[0].distanceKm).toBeLessThan(10);

    // 3. Search with Pet B (different embedding) against lost pets should NOT match Whiskers
    const searchMiss = await app.request('/api/pets/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        petType: 'cat',
        statusFilter: 'lost',
        threshold: 0.7,
        images: [{ bodyBase64: petBCharB64, hasFace: false }],
      }),
    });
    expect(searchMiss.status).toBe(200);
    const missData = await searchMiss.json();
    expect(missData.matches).toHaveLength(0);

    // 4. List & delete reports
    const listRes = await app.request('/api/pets/reports?status=found');
    expect(listRes.status).toBe(200);
    const listData = await listRes.json();
    expect(listData.reports).toHaveLength(1);

    const delRes = await app.request(`/api/pets/reports/${foundBody.reportId}`, {
      method: 'DELETE',
    });
    expect(delRes.status).toBe(200);
  });

  it('blends prototype and max single-image similarity in repository search', () => {
    repo.createReport({
      petType: 'cat',
      status: 'lost',
      petName: 'BlendCat',
      description: 'Tabby',
      location: 'Runcorn',
      additionalInfo: { microchip: false, collar: false, injuries: false, distinctiveFeatures: '' },
      prototype: { face: l2Normalize([1, 1, 0, 0]), body: l2Normalize([1, 1, 0, 0]) },
      images: [
        {
          imageUrl: '/uploads/1.jpg',
          hasFace: true,
          faceEmbedding: l2Normalize([1, 0, 0, 0]),
          bodyEmbedding: l2Normalize([1, 0, 0, 0]),
        },
        {
          imageUrl: '/uploads/2.jpg',
          hasFace: true,
          faceEmbedding: l2Normalize([0, 1, 0, 0]),
          bodyEmbedding: l2Normalize([0, 1, 0, 0]),
        },
      ],
    });

    const qVec = l2Normalize([1, 0, 0, 0]);
    const matches = repo.searchMatches({
      petType: 'cat',
      queryImages: [{ face: qVec, body: qVec }],
      prototype: { face: qVec, body: qVec },
      statusFilter: 'lost',
      threshold: 0.5,
      limit: 5,
    });
    expect(matches).toHaveLength(1);
    // protoSim = 1/sqrt(2) ~= 0.7071, maxImgSim = 1.0 -> 50/50 blend ~= 0.8536
    expect(matches[0].bestSimilarity).toBeCloseTo(0.5 * Math.SQRT1_2 + 0.5 * 1.0, 3);
  });

  it('rejects invalid lost pet reports missing petName or contact info', async () => {
    const res = await app.request('/api/pets/reports', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        petType: 'dog',
        status: 'lost',
        location: 'London',
        coordinates: { latitude: 51.5, longitude: -0.1 },
        images: [{ bodyBase64: TINY_JPEG_B64, hasFace: false }],
      }),
    });
    expect(res.status).toBe(400);
  });

  it('POST /api/contact validates and stores contact messages', async () => {
    const badRes = await app.request('/api/contact', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name: 'Sam', email: 'not-an-email', subject: 'Hi', message: 'Test' }),
    });
    expect(badRes.status).toBe(400);

    const okRes = await app.request('/api/contact', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        name: 'Sam',
        email: 'sam@example.com',
        subject: 'Question',
        message: 'Great app!',
      }),
    });
    expect(okRes.status).toBe(201);
    const data = await okRes.json();
    expect(data.id).toBeTruthy();
  });
});
