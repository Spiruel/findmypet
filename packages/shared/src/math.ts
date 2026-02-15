import type { Coordinates } from './schemas.js';

export function l2Normalize(vec: number[]): number[] {
  if (vec.length === 0) return [];
  let sumSq = 0;
  for (let i = 0; i < vec.length; i++) {
    sumSq += vec[i] * vec[i];
  }
  const norm = Math.sqrt(sumSq);
  if (norm === 0) return vec.map(() => 0);
  return vec.map((v) => v / norm);
}

export function cosineSimilarity(a: number[], b: number[]): number {
  if (a.length === 0 || a.length !== b.length) return 0;
  let dot = 0;
  let normA = 0;
  let normB = 0;
  for (let i = 0; i < a.length; i++) {
    dot += a[i] * b[i];
    normA += a[i] * a[i];
    normB += b[i] * b[i];
  }
  const denom = Math.sqrt(normA) * Math.sqrt(normB);
  if (denom === 0) return 0;
  return Math.max(-1, Math.min(1, dot / denom));
}

export function averageEmbeddings(vectors: number[][]): number[] {
  if (vectors.length === 0) return [];
  const dim = vectors[0].length;
  if (dim === 0) return [];
  const sum = new Array<number>(dim).fill(0);
  let validCount = 0;
  for (const vec of vectors) {
    if (vec.length !== dim) continue;
    for (let i = 0; i < dim; i++) {
      sum[i] += vec[i];
    }
    validCount++;
  }
  if (validCount === 0) return [];
  for (let i = 0; i < dim; i++) {
    sum[i] /= validCount;
  }
  return l2Normalize(sum);
}

const EARTH_RADIUS_KM = 6371;

export function haversineKm(a: Coordinates, b: Coordinates): number {
  const toRad = (deg: number) => (deg * Math.PI) / 180;
  const dLat = toRad(b.latitude - a.latitude);
  const dLon = toRad(b.longitude - a.longitude);
  const lat1 = toRad(a.latitude);
  const lat2 = toRad(b.latitude);

  const sinDLat = Math.sin(dLat / 2);
  const sinDLon = Math.sin(dLon / 2);
  const h = sinDLat * sinDLat + Math.cos(lat1) * Math.cos(lat2) * sinDLon * sinDLon;
  const c = 2 * Math.atan2(Math.sqrt(h), Math.sqrt(1 - h));
  return EARTH_RADIUS_KM * c;
}

export interface FuseSimilarityInput {
  faceSim?: number;
  bodySim?: number;
  faceWeight?: number;
  distanceKm?: number;
  geoBoostMax?: number;
}

/**
 * Fuses face similarity, optional body/coat similarity, and optional geographic proximity.
 * Geo proximity only provides a gentle tie-breaker boost (up to geoBoostMax) and decays
 * smoothly over ~25 km so pets found far away are never unfairly penalized out of results.
 */
export function combinePrototypeAndBestImage(
  protoSim?: number,
  maxImgSim?: number,
  protoWeight = 0.5
): number | undefined {
  const hasProto = typeof protoSim === 'number' && Number.isFinite(protoSim);
  const hasMax = typeof maxImgSim === 'number' && Number.isFinite(maxImgSim);
  if (hasProto && hasMax) {
    return protoWeight * protoSim + (1 - protoWeight) * maxImgSim;
  }
  return hasProto ? protoSim : hasMax ? maxImgSim : undefined;
}

export function fuseSimilarity({
  faceSim,
  bodySim,
  faceWeight = 0.70,
  distanceKm,
  geoBoostMax = 0.05,
}: FuseSimilarityInput): number {
  const hasFace = typeof faceSim === 'number' && Number.isFinite(faceSim);
  const hasBody = typeof bodySim === 'number' && Number.isFinite(bodySim);

  let visualScore = 0;
  if (hasFace && hasBody) {
    visualScore = faceWeight * faceSim + (1 - faceWeight) * bodySim;
  } else if (hasFace) {
    visualScore = faceSim;
  } else if (hasBody) {
    visualScore = bodySim;
  }

  let geoBoost = 0;
  if (typeof distanceKm === 'number' && Number.isFinite(distanceKm) && distanceKm >= 0) {
    geoBoost = geoBoostMax * Math.exp(-distanceKm / 25);
  }

  return Math.max(0, Math.min(1, visualScore + geoBoost));
}
