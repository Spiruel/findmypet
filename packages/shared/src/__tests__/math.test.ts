import { describe, expect, it } from 'vitest';
import {
  averageEmbeddings,
  combinePrototypeAndBestImage,
  cosineSimilarity,
  fuseSimilarity,
  haversineKm,
  l2Normalize,
} from '../math.js';

describe('@findmypet/shared math utilities', () => {
  it('l2Normalize normalizes vectors to unit length and handles empty/zero vectors', () => {
    const unit = l2Normalize([3, 4]);
    expect(unit[0]).toBeCloseTo(0.6, 6);
    expect(unit[1]).toBeCloseTo(0.8, 6);
    expect(l2Normalize([])).toEqual([]);
    expect(l2Normalize([0, 0, 0])).toEqual([0, 0, 0]);
  });

  it('cosineSimilarity handles identical, orthogonal, mismatched, and zero vectors', () => {
    expect(cosineSimilarity([1, 0, 0], [1, 0, 0])).toBeCloseTo(1, 6);
    expect(cosineSimilarity([1, 0], [0, 1])).toBeCloseTo(0, 6);
    expect(cosineSimilarity([1, 2], [1])).toBe(0);
    expect(cosineSimilarity([0, 0], [1, 1])).toBe(0);
  });

  it('averageEmbeddings computes an L2-normalized prototype across multiple photos', () => {
    const proto = averageEmbeddings([
      [1, 0],
      [0, 1],
    ]);
    expect(proto[0]).toBeCloseTo(Math.SQRT1_2, 6);
    expect(proto[1]).toBeCloseTo(Math.SQRT1_2, 6);
    expect(averageEmbeddings([])).toEqual([]);
  });

  it('haversineKm computes approximate distance between Manchester and London', () => {
    const manchester = { latitude: 53.4808, longitude: -2.2426 };
    const london = { latitude: 51.5074, longitude: -0.1278 };
    const km = haversineKm(manchester, london);
    expect(km).toBeGreaterThan(255);
    expect(km).toBeLessThan(275);
    expect(haversineKm(manchester, manchester)).toBeCloseTo(0, 6);
  });

  it('fuseSimilarity combines face, body, and decaying geographic proximity', () => {
    expect(fuseSimilarity({ faceSim: 0.8 })).toBeCloseTo(0.8, 6);
    expect(fuseSimilarity({ bodySim: 0.7 })).toBeCloseTo(0.7, 6);
    expect(fuseSimilarity({ faceSim: 0.8, bodySim: 0.6 })).toBeCloseTo(
      0.70 * 0.8 + 0.30 * 0.6,
      6
    );
    expect(fuseSimilarity({ faceSim: 0.8, bodySim: 0.6, faceWeight: 0.65 })).toBeCloseTo(
      0.65 * 0.8 + 0.35 * 0.6,
      6
    );

    const nearby = fuseSimilarity({ faceSim: 0.75, distanceKm: 1 });
    const far = fuseSimilarity({ faceSim: 0.75, distanceKm: 100 });
    expect(nearby).toBeGreaterThan(far);
    expect(nearby).toBeLessThanOrEqual(0.8);
  });

  it('combinePrototypeAndBestImage blends prototype and max image similarity', () => {
    expect(combinePrototypeAndBestImage(0.8, 0.9)).toBeCloseTo(0.85, 6);
    expect(combinePrototypeAndBestImage(0.8, undefined)).toBeCloseTo(0.8, 6);
    expect(combinePrototypeAndBestImage(undefined, 0.9)).toBeCloseTo(0.9, 6);
    expect(combinePrototypeAndBestImage(undefined, undefined)).toBeUndefined();
  });
});
