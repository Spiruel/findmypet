#!/usr/bin/env python3
"""Reproducible evaluation of the kept FindMyPet ML pipeline against R0 legacy baseline.

Uses the actual production modules (`PetFaceDetector` with `PetBodyCropper`,
`PetFaceEmbedder`, `DINOv3Embedder`, and `MegaDescriptorEmbedder`) and evaluates
on `uk_pets_v1` (`legacy_153`, `clean_dedup`, and `callie_enrolled`).

Usage:
  .venv/bin/python benchmarks/hillclimb.py --split legacy_153
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np

SERVICE_ROOT = Path(__file__).resolve().parent.parent
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app.config import settings
from app.detector import PetFaceDetector
from app.embedders.base import BaseEmbedder, average_embeddings_np
from app.embedders.dinov3 import DINOv3Embedder
from app.embedders.megadescriptor import MegaDescriptorEmbedder
from app.embedders.petface import PetFaceEmbedder
from app.image_utils import decode_upload_to_rgb
from benchmarks.eval_protocol import (
    BENCHMARK_CACHE_DIR,
    DatasetSplit,
    evaluate_legacy_baseline,
    evaluate_pet_score_matrix,
    get_split,
    image_abs_path,
)

BENCHMARK_CACHE_DIR.mkdir(parents=True, exist_ok=True)


def run_detection_and_body_crop(
    records: list[dict[str, Any]],
) -> tuple[dict[str, dict[str, Any]], float]:
    """Run production PetFaceDetector (including YOLO11n tight PetBodyCropper)."""
    detector = PetFaceDetector(device="cpu")
    detector.warm_up()

    out: dict[str, dict[str, Any]] = {}
    latencies: list[float] = []
    for idx, rec in enumerate(records):
        rgb = decode_upload_to_rgb(image_abs_path(rec).read_bytes())
        t0 = time.perf_counter()
        cands = detector.detect_and_align(rgb, pet_type="cat", image_index=idx)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        latencies.append(dt_ms)

        face_cands = [c for c in cands if c.has_face]
        chosen = max(face_cands, key=lambda c: c.confidence) if face_cands else cands[0]
        out[rec["id"]] = {
            "has_face": chosen.has_face,
            "confidence": float(chosen.confidence),
            "aligned_rgb": chosen.aligned_rgb,
            "body_rgb": chosen.body_rgb,
            "latency_ms": dt_ms,
        }
    return out, float(np.median(latencies))


def embed_channel(
    records: list[dict[str, Any]],
    det_map: dict[str, dict[str, Any]],
    embedder: BaseEmbedder,
    target_key: str,
    flip_tta: bool,
    require_face: bool,
) -> tuple[dict[str, np.ndarray | None], float]:
    embedder.warm_up()
    vecs: dict[str, np.ndarray | None] = {}
    latencies: list[float] = []
    for rec in records:
        info = det_map[rec["id"]]
        if require_face and not info["has_face"]:
            vecs[rec["id"]] = None
            continue
        img = info[target_key]
        t0 = time.perf_counter()
        vecs[rec["id"]] = embedder.embed_rgb(img, pet_type="cat", flip_tta=flip_tta)
        latencies.append((time.perf_counter() - t0) * 1000.0)
    return vecs, float(np.median(latencies)) if latencies else 0.0


def build_pet_sim_matrix(
    split: DatasetSplit,
    emb_map: dict[str, np.ndarray | None],
    agg_mode: str = "blend_50",
) -> tuple[np.ndarray, np.ndarray]:
    n_q = len(split.query_records)
    n_p = len(split.gallery_pets)
    sim_matrix = np.full((n_q, n_p), -1e9, dtype=np.float64)
    detected_mask = np.zeros(n_q, dtype=bool)

    gal_by_pet: dict[str, list[np.ndarray]] = {p: [] for p in split.gallery_pets}
    for gr in split.gallery_records:
        v = emb_map.get(gr["id"])
        if v is not None:
            gal_by_pet[gr["identity"]].append(v)

    proto_by_pet = {p: average_embeddings_np(vecs) for p, vecs in gal_by_pet.items()}

    for i, qr in enumerate(split.query_records):
        qv = emb_map.get(qr["id"])
        if qv is None:
            continue
        detected_mask[i] = True
        for j, pet in enumerate(split.gallery_pets):
            vecs = gal_by_pet[pet]
            proto = proto_by_pet[pet]
            if not vecs or proto is None:
                continue
            s_max = max(float(np.dot(qv, gv)) for gv in vecs)
            s_proto = float(np.dot(qv, proto))
            if agg_mode == "max_img":
                sim_matrix[i, j] = s_max
            elif agg_mode == "max_proto_or_img":
                sim_matrix[i, j] = max(s_proto, s_max)
            elif agg_mode == "blend_50":
                sim_matrix[i, j] = 0.5 * s_proto + 0.5 * s_max
            else:
                raise ValueError(agg_mode)
    return sim_matrix, detected_mask


def fuse_face_and_body(
    face_sim: np.ndarray,
    face_det: np.ndarray,
    body_sim: np.ndarray,
    face_weight: float = 0.70,
) -> tuple[np.ndarray, np.ndarray]:
    out = np.where(
        face_det[:, None],
        face_weight * face_sim + (1.0 - face_weight) * body_sim,
        body_sim,
    )
    return out, np.ones(len(face_det), dtype=bool)


def print_row(res: dict[str, Any]) -> None:
    at27 = res.get("at_027_e2e")
    at27_s = f"{at27['f1']:.3f} (P={at27['precision']:.2f}/R={at27['recall']:.2f})" if at27 else "n/a"
    geo = f"{res['geo_e2e_best_f1']:.3f} (P={res['geo_e2e_best_precision']:.2f})"
    hp = res["hard_pets_best"]
    print(
        f"{res['run_name']:<38} | det={res['n_detected']:>3}/{res['n_query']} | "
        f"R@1={res['closed_rank1']:.3f} | F1={res['e2e_best_f1']:.3f} | "
        f"AUC={res['e2e_roc_auc']:.3f} | R@FAR5={res['e2e_recall_at_far5']:.3f} | "
        f"R@P90={res['e2e_recall_at_p90']:.3f} | gap={res['gen_imp_gap_det']:.3f} | "
        f"geoF1={geo} | @0.27={at27_s} | coco={hp.get('coco',0):.2f} clara={hp.get('clara',0):.2f} thund={hp.get('thunder',0):.2f} | "
        f"{res['latency_ms'] or 0:.0f}ms"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", default="legacy_153")
    args = parser.parse_args()

    split = get_split(args.split)
    all_records = split.gallery_records + split.query_records

    results: list[dict[str, Any]] = []
    if args.split == "legacy_153":
        r0 = evaluate_legacy_baseline("legacy_153")
        results.append(r0)
        print_row(r0)

    det_map, det_ms = run_detection_and_body_crop(all_records)

    petface = PetFaceEmbedder()
    dinov3 = DINOv3Embedder()

    pf_vecs, pf_ms = embed_channel(
        all_records, det_map, petface, "aligned_rgb", flip_tta=settings.enable_flip_tta, require_face=True
    )
    dino_vecs, dino_ms = embed_channel(
        all_records, det_map, dinov3, "body_rgb", flip_tta=settings.enable_body_flip_tta, require_face=False
    )

    f_max, f_det = build_pet_sim_matrix(split, pf_vecs, "max_img")
    r1_max = evaluate_pet_score_matrix("R1_prod_petface_maxImg", f_max, split, f_det, det_ms + pf_ms)
    results.append(r1_max); print_row(r1_max)

    f_blend, _ = build_pet_sim_matrix(split, pf_vecs, "blend_50")
    r1_blend = evaluate_pet_score_matrix("R1_prod_petface_blend50", f_blend, split, f_det, det_ms + pf_ms)
    results.append(r1_blend); print_row(r1_blend)

    d_blend, d_det = build_pet_sim_matrix(split, dino_vecs, "blend_50")
    r2_dino = evaluate_pet_score_matrix("R2_prod_dinov3_y11body", d_blend, split, d_det, det_ms + dino_ms, cosine_073_comparable=False)
    results.append(r2_dino); print_row(r2_dino)

    h_sim, h_det = fuse_face_and_body(f_blend, f_det, d_blend, face_weight=0.70)
    r3_prod = evaluate_pet_score_matrix("R3_prod_hybrid_pf_dino_fw0.70", h_sim, split, h_det, det_ms + pf_ms + dino_ms, cosine_073_comparable=False)
    results.append(r3_prod); print_row(r3_prod)

    out = BENCHMARK_CACHE_DIR / f"prod_eval_{args.split}.json"
    out.write_text(json.dumps(results, indent=2) + "\n")
    print(f"\nSaved {len(results)} production verification results to {out}")


if __name__ == "__main__":
    main()
