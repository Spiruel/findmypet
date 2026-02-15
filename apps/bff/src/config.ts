import 'dotenv/config';
import path from 'node:path';

export interface R2Config {
  endpoint: string;
  accessKeyId: string;
  secretAccessKey: string;
  bucket: string;
  publicUrl: string;
}

export interface BffConfig {
  port: number;
  mlServiceUrl: string;
  mlTimeoutMs: number;
  databasePath: string;
  localUploadDir: string;
  publicBaseUrl: string;
  corsOrigins: string[];
  serveStatic: boolean;
  staticDir: string;
  r2: R2Config | null;
}

function parseBool(value: string | undefined, fallback: boolean): boolean {
  if (value === undefined) return fallback;
  return value.trim().toLowerCase() === 'true';
}

export function loadConfig(env: NodeJS.ProcessEnv = process.env): BffConfig {
  const r2Endpoint = env.R2_ENDPOINT?.trim() || '';
  const r2AccessKeyId = env.R2_ACCESS_KEY_ID?.trim() || '';
  const r2SecretAccessKey = env.R2_SECRET_ACCESS_KEY?.trim() || '';
  const r2Bucket = env.R2_BUCKET?.trim() || '';
  const r2PublicUrl = env.R2_PUBLIC_URL?.trim() || '';

  const hasAllR2 =
    Boolean(r2Endpoint) &&
    Boolean(r2AccessKeyId) &&
    Boolean(r2SecretAccessKey) &&
    Boolean(r2Bucket) &&
    Boolean(r2PublicUrl);

  const corsOrigins = (env.CORS_ORIGINS || 'http://localhost:5173')
    .split(',')
    .map((origin) => origin.trim())
    .filter(Boolean);

  return {
    port: Number(env.PORT || 3001),
    mlServiceUrl: (env.ML_SERVICE_URL || 'http://127.0.0.1:8001').replace(/\/+$/, ''),
    mlTimeoutMs: Number(env.ML_TIMEOUT_MS || 60_000),
    databasePath: path.resolve(env.DATABASE_PATH || './data/findmypet.sqlite'),
    localUploadDir: path.resolve(env.LOCAL_UPLOAD_DIR || './data/uploads'),
    publicBaseUrl: (env.PUBLIC_BASE_URL || 'http://localhost:3001').replace(/\/+$/, ''),
    corsOrigins,
    serveStatic: parseBool(env.SERVE_STATIC, false),
    staticDir: path.resolve(env.STATIC_DIR || '../web/dist'),
    r2: hasAllR2
      ? {
          endpoint: r2Endpoint,
          accessKeyId: r2AccessKeyId,
          secretAccessKey: r2SecretAccessKey,
          bucket: r2Bucket,
          publicUrl: r2PublicUrl.replace(/\/+$/, ''),
        }
      : null,
  };
}
