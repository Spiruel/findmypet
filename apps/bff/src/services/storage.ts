import { PutObjectCommand, S3Client } from '@aws-sdk/client-s3';
import crypto from 'node:crypto';
import fs from 'node:fs/promises';
import path from 'node:path';
import type { R2Config } from '../config.js';

export interface StorageService {
  readonly mode: 'r2' | 'local';
  saveJpeg(buffer: Buffer, keyPrefix?: string): Promise<string>;
}

export class R2StorageService implements StorageService {
  readonly mode = 'r2' as const;
  private readonly client: S3Client;
  private readonly bucket: string;
  private readonly publicUrl: string;

  constructor(config: R2Config) {
    this.bucket = config.bucket;
    this.publicUrl = config.publicUrl.replace(/\/+$/, '');
    this.client = new S3Client({
      region: 'auto',
      endpoint: config.endpoint,
      credentials: {
        accessKeyId: config.accessKeyId,
        secretAccessKey: config.secretAccessKey,
      },
    });
  }

  async saveJpeg(buffer: Buffer, keyPrefix = 'aligned'): Promise<string> {
    const cleanPrefix = keyPrefix.replace(/^\/+|\/+$/g, '');
    const key = `${cleanPrefix}/${crypto.randomUUID()}.jpg`;
    await this.client.send(
      new PutObjectCommand({
        Bucket: this.bucket,
        Key: key,
        Body: buffer,
        ContentType: 'image/jpeg',
      })
    );
    return `${this.publicUrl}/${key}`;
  }
}

export class LocalStorageService implements StorageService {
  readonly mode = 'local' as const;
  private readonly uploadDir: string;

  constructor(uploadDir: string) {
    this.uploadDir = uploadDir;
  }

  async saveJpeg(buffer: Buffer): Promise<string> {
    await fs.mkdir(this.uploadDir, { recursive: true });
    const filename = `${crypto.randomUUID()}.jpg`;
    const filePath = path.join(this.uploadDir, filename);
    await fs.writeFile(filePath, buffer);
    return `/uploads/${filename}`;
  }
}

export function createStorageService(r2: R2Config | null, localUploadDir: string): StorageService {
  if (r2) {
    return new R2StorageService(r2);
  }
  return new LocalStorageService(localUploadDir);
}
