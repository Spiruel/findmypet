import {
  combinePrototypeAndBestImage,
  cosineSimilarity,
  fuseSimilarity,
  haversineKm,
  type AdditionalInfo,
  type Coordinates,
  type EmbeddingVectorSet,
  type MatchedImage,
  type PetMatchGroup,
  type PetType,
  type ReportStatus,
} from '@findmypet/shared';
import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { DatabaseSync } from 'node:sqlite';

export interface CreateReportRecordInput {
  petType: PetType;
  status: ReportStatus;
  petName?: string | null;
  description: string;
  location: string;
  coordinates?: Coordinates | null;
  contactEmail?: string | null;
  contactPhone?: string | null;
  additionalInfo: AdditionalInfo;
  prototype: EmbeddingVectorSet;
  images: Array<{
    imageUrl: string;
    hasFace: boolean;
    faceEmbedding?: number[];
    bodyEmbedding?: number[];
  }>;
}

export interface SearchMatchesInput {
  petType: PetType;
  queryImages: EmbeddingVectorSet[];
  prototype: EmbeddingVectorSet;
  statusFilter: 'all' | 'lost' | 'found';
  threshold: number;
  limit: number;
  coordinates?: Coordinates;
  excludeReportId?: string;
}

export interface PetReportSummary {
  reportId: string;
  status: ReportStatus;
  petType: PetType;
  petName: string | null;
  description: string;
  location: string;
  coordinates: Coordinates | null;
  contactEmail: string | null;
  contactPhone: string | null;
  additionalInfo: AdditionalInfo;
  createdAt: string;
  imageUrls: string[];
}

interface ReportRow {
  id: string;
  status: ReportStatus;
  pet_type: PetType;
  pet_name: string | null;
  description: string;
  location: string;
  latitude: number | null;
  longitude: number | null;
  contact_email: string | null;
  contact_phone: string | null;
  additional_info_json: string;
  prototype_face_json: string | null;
  prototype_body_json: string | null;
  created_at: string;
}

interface ImageRow {
  id: string;
  report_id: string;
  image_url: string;
  has_face: number;
  face_embedding_json: string | null;
  body_embedding_json: string | null;
}

function parseVector(jsonStr: string | null): number[] | undefined {
  if (!jsonStr) return undefined;
  const parsed = JSON.parse(jsonStr);
  return Array.isArray(parsed) ? parsed : undefined;
}

export class PetRepository {
  private readonly db: DatabaseSync;

  constructor(databasePath: string) {
    if (databasePath !== ':memory:') {
      fs.mkdirSync(path.dirname(databasePath), { recursive: true });
    }
    this.db = new DatabaseSync(databasePath);
    this.db.exec('PRAGMA journal_mode = WAL;');
    this.db.exec('PRAGMA foreign_keys = ON;');
    this.initSchema();
  }

  private initSchema(): void {
    this.db.exec(`
      CREATE TABLE IF NOT EXISTS pet_reports (
        id TEXT PRIMARY KEY,
        status TEXT NOT NULL CHECK (status IN ('lost', 'found')),
        pet_type TEXT NOT NULL CHECK (pet_type IN ('cat', 'dog')),
        pet_name TEXT,
        description TEXT NOT NULL DEFAULT '',
        location TEXT NOT NULL,
        latitude REAL,
        longitude REAL,
        contact_email TEXT,
        contact_phone TEXT,
        additional_info_json TEXT NOT NULL DEFAULT '{}',
        prototype_face_json TEXT,
        prototype_body_json TEXT,
        created_at TEXT NOT NULL
      );

      CREATE INDEX IF NOT EXISTS idx_pet_reports_type_status
        ON pet_reports (pet_type, status, created_at DESC);

      CREATE TABLE IF NOT EXISTS pet_images (
        id TEXT PRIMARY KEY,
        report_id TEXT NOT NULL REFERENCES pet_reports(id) ON DELETE CASCADE,
        image_url TEXT NOT NULL,
        has_face INTEGER NOT NULL DEFAULT 1,
        face_embedding_json TEXT,
        body_embedding_json TEXT,
        created_at TEXT NOT NULL
      );

      CREATE INDEX IF NOT EXISTS idx_pet_images_report_id
        ON pet_images (report_id);

      CREATE TABLE IF NOT EXISTS contact_messages (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        subject TEXT NOT NULL,
        message TEXT NOT NULL,
        created_at TEXT NOT NULL
      );
    `);
  }

  close(): void {
    this.db.close();
  }

  countReports(): number {
    const row = this.db.prepare('SELECT COUNT(*) AS count FROM pet_reports').get() as {
      count: number;
    };
    return Number(row.count);
  }

  createReport(input: CreateReportRecordInput): { reportId: string; createdAt: string } {
    const reportId = crypto.randomUUID();
    const createdAt = new Date().toISOString();

    const insertReport = this.db.prepare(`
      INSERT INTO pet_reports (
        id, status, pet_type, pet_name, description, location,
        latitude, longitude, contact_email, contact_phone,
        additional_info_json, prototype_face_json, prototype_body_json, created_at
      ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    `);

    const insertImage = this.db.prepare(`
      INSERT INTO pet_images (
        id, report_id, image_url, has_face, face_embedding_json, body_embedding_json, created_at
      ) VALUES (?, ?, ?, ?, ?, ?, ?)
    `);

    this.db.exec('BEGIN');
    try {
      insertReport.run(
        reportId,
        input.status,
        input.petType,
        input.petName?.trim() || null,
        input.description,
        input.location,
        input.coordinates?.latitude ?? null,
        input.coordinates?.longitude ?? null,
        input.contactEmail?.trim() || null,
        input.contactPhone?.trim() || null,
        JSON.stringify(input.additionalInfo),
        input.prototype.face ? JSON.stringify(input.prototype.face) : null,
        input.prototype.body ? JSON.stringify(input.prototype.body) : null,
        createdAt
      );

      for (const img of input.images) {
        insertImage.run(
          crypto.randomUUID(),
          reportId,
          img.imageUrl,
          img.hasFace ? 1 : 0,
          img.faceEmbedding ? JSON.stringify(img.faceEmbedding) : null,
          img.bodyEmbedding ? JSON.stringify(img.bodyEmbedding) : null,
          createdAt
        );
      }

      this.db.exec('COMMIT');
      return { reportId, createdAt };
    } catch (error) {
      this.db.exec('ROLLBACK');
      throw error;
    }
  }

  searchMatches(input: SearchMatchesInput): PetMatchGroup[] {
    const clauses = ['pet_type = ?'];
    const params: Array<string> = [input.petType];

    if (input.statusFilter !== 'all') {
      clauses.push('status = ?');
      params.push(input.statusFilter);
    }
    if (input.excludeReportId) {
      clauses.push('id != ?');
      params.push(input.excludeReportId);
    }

    const reportRows = this.db
      .prepare(
        `SELECT * FROM pet_reports WHERE ${clauses.join(' AND ')} ORDER BY created_at DESC`
      )
      .all(...params) as unknown as ReportRow[];

    if (reportRows.length === 0) return [];

    const imagesByReport = new Map<string, ImageRow[]>();
    const imageStmt = this.db.prepare('SELECT * FROM pet_images WHERE report_id = ?');
    for (const report of reportRows) {
      const imgs = imageStmt.all(report.id) as unknown as ImageRow[];
      imagesByReport.set(report.id, imgs);
    }

    const results: PetMatchGroup[] = [];

    for (const report of reportRows) {
      const reportCoords: Coordinates | null =
        report.latitude !== null && report.longitude !== null
          ? { latitude: report.latitude, longitude: report.longitude }
          : null;

      const distanceKm =
        input.coordinates && reportCoords
          ? Number(haversineKm(input.coordinates, reportCoords).toFixed(2))
          : undefined;

      const protoFace = parseVector(report.prototype_face_json);
      const protoBody = parseVector(report.prototype_body_json);

      const protoFaceSim =
        input.prototype.face && protoFace
          ? cosineSimilarity(input.prototype.face, protoFace)
          : undefined;
      const protoBodySim =
        input.prototype.body && protoBody
          ? cosineSimilarity(input.prototype.body, protoBody)
          : undefined;

      const reportImages = imagesByReport.get(report.id) ?? [];
      const matchedImages: MatchedImage[] = [];

      let maxImgFaceSim: number | undefined;
      let maxImgBodySim: number | undefined;

      for (const imgRow of reportImages) {
        const storedFace = parseVector(imgRow.face_embedding_json);
        const storedBody = parseVector(imgRow.body_embedding_json);

        let bestPairFace: number | undefined;
        let bestPairBody: number | undefined;
        let bestPairScore = -1;

        for (const qImg of input.queryImages) {
          const fSim =
            qImg.face && storedFace ? cosineSimilarity(qImg.face, storedFace) : undefined;
          const bSim =
            qImg.body && storedBody ? cosineSimilarity(qImg.body, storedBody) : undefined;
          const score = fuseSimilarity({ faceSim: fSim, bodySim: bSim });

          if (score > bestPairScore) {
            bestPairScore = score;
            bestPairFace = fSim;
            bestPairBody = bSim;
          }
        }

        if (bestPairFace !== undefined) {
          maxImgFaceSim =
            maxImgFaceSim === undefined ? bestPairFace : Math.max(maxImgFaceSim, bestPairFace);
        }
        if (bestPairBody !== undefined) {
          maxImgBodySim =
            maxImgBodySim === undefined ? bestPairBody : Math.max(maxImgBodySim, bestPairBody);
        }

        if (bestPairScore >= 0) {
          matchedImages.push({
            imageId: imgRow.id,
            imageUrl: imgRow.image_url,
            similarity: Number(bestPairScore.toFixed(4)),
            faceSimilarity:
              bestPairFace !== undefined ? Number(bestPairFace.toFixed(4)) : undefined,
            bodySimilarity:
              bestPairBody !== undefined ? Number(bestPairBody.toFixed(4)) : undefined,
          });
        }
      }

      matchedImages.sort((a, b) => b.similarity - a.similarity);

      // Blend prototype-level and best single-image similarity per channel (50/50)
      const bestFace = combinePrototypeAndBestImage(protoFaceSim, maxImgFaceSim);
      const bestBody = combinePrototypeAndBestImage(protoBodySim, maxImgBodySim);

      const visualScore = fuseSimilarity({ faceSim: bestFace, bodySim: bestBody });
      if (visualScore < input.threshold) {
        continue;
      }

      const finalScore = fuseSimilarity({
        faceSim: bestFace,
        bodySim: bestBody,
        distanceKm,
      });

      const parsedAdditional = JSON.parse(report.additional_info_json || '{}') as Partial<AdditionalInfo>;

      results.push({
        reportId: report.id,
        status: report.status,
        petType: report.pet_type,
        petName: report.pet_name,
        description: report.description,
        location: report.location,
        coordinates: reportCoords,
        contactEmail: report.contact_email,
        contactPhone: report.contact_phone,
        additionalInfo: {
          microchip: Boolean(parsedAdditional.microchip),
          collar: Boolean(parsedAdditional.collar),
          injuries: Boolean(parsedAdditional.injuries),
          distinctiveFeatures: parsedAdditional.distinctiveFeatures ?? '',
        },
        createdAt: report.created_at,
        bestSimilarity: Number(finalScore.toFixed(4)),
        faceSimilarity: bestFace !== undefined ? Number(bestFace.toFixed(4)) : undefined,
        bodySimilarity: bestBody !== undefined ? Number(bestBody.toFixed(4)) : undefined,
        distanceKm,
        matchedImages,
      });
    }

    results.sort((a, b) => b.bestSimilarity - a.bestSimilarity);
    return results.slice(0, input.limit);
  }

  listReports(filters: {
    petType?: PetType;
    status?: ReportStatus;
    limit?: number;
  }): PetReportSummary[] {
    const clauses: string[] = [];
    const params: Array<string | number> = [];

    if (filters.petType) {
      clauses.push('pet_type = ?');
      params.push(filters.petType);
    }
    if (filters.status) {
      clauses.push('status = ?');
      params.push(filters.status);
    }

    const where = clauses.length > 0 ? `WHERE ${clauses.join(' AND ')}` : '';
    const limit = Math.min(Math.max(filters.limit ?? 50, 1), 200);
    params.push(limit);

    const rows = this.db
      .prepare(`SELECT * FROM pet_reports ${where} ORDER BY created_at DESC LIMIT ?`)
      .all(...params) as unknown as ReportRow[];

    const imageStmt = this.db.prepare('SELECT image_url FROM pet_images WHERE report_id = ?');

    return rows.map((row) => {
      const imgs = imageStmt.all(row.id) as Array<{ image_url: string }>;
      const parsedAdditional = JSON.parse(row.additional_info_json || '{}') as Partial<AdditionalInfo>;
      return {
        reportId: row.id,
        status: row.status,
        petType: row.pet_type,
        petName: row.pet_name,
        description: row.description,
        location: row.location,
        coordinates:
          row.latitude !== null && row.longitude !== null
            ? { latitude: row.latitude, longitude: row.longitude }
            : null,
        contactEmail: row.contact_email,
        contactPhone: row.contact_phone,
        additionalInfo: {
          microchip: Boolean(parsedAdditional.microchip),
          collar: Boolean(parsedAdditional.collar),
          injuries: Boolean(parsedAdditional.injuries),
          distinctiveFeatures: parsedAdditional.distinctiveFeatures ?? '',
        },
        createdAt: row.created_at,
        imageUrls: imgs.map((i) => i.image_url),
      };
    });
  }

  deleteReport(reportId: string): boolean {
    const result = this.db.prepare('DELETE FROM pet_reports WHERE id = ?').run(reportId);
    return Number(result.changes) > 0;
  }

  createContactMessage(input: {
    name: string;
    email: string;
    subject: string;
    message: string;
  }): { id: string; createdAt: string } {
    const id = crypto.randomUUID();
    const createdAt = new Date().toISOString();
    this.db
      .prepare(
        'INSERT INTO contact_messages (id, name, email, subject, message, created_at) VALUES (?, ?, ?, ?, ?, ?)'
      )
      .run(id, input.name, input.email, input.subject, input.message, createdAt);
    return { id, createdAt };
  }
}
