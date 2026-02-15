"""Unified evaluation protocol matching legacy docs/EVALUATION.md + end-to-end 153-query metrics."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.metrics import roc_auc_score

MONOREPO_ROOT = Path(__file__).resolve().parent.parent.parent.parent
DATA_ROOT = MONOREPO_ROOT / "data"
UK_PETS_DIR = DATA_ROOT / "datasets" / "uk_pets_v1"
LEGACY_BASELINE_DIR = DATA_ROOT / "legacy_baseline"
BENCHMARK_CACHE_DIR = Path(__file__).resolve().parent / "_cache"

HARD_PETS = ("coco", "clara", "thunder", "lightning", "morgana")


@dataclass
class DatasetSplit:
    name: str
    gallery_records: list[dict[str, Any]]
    query_records: list[dict[str, Any]]
    gallery_pets: list[str]
    gallery_pet_locs: dict[str, str]
    ident_locs: dict[str, str]


def load_manifest() -> dict[str, Any]:
    return json.loads((UK_PETS_DIR / "manifest.json").read_text())


def get_split(split_name: str = "legacy_153") -> DatasetSplit:
    manifest = load_manifest()
    records = manifest["records"]

    if split_name == "legacy_153":
        gal = [r for r in records if r["split"] == "gallery" and r["in_legacy_protocol"]]
        qry = [
            r
            for r in records
            if r["split"] in ("query", "impostor_query") and r["in_legacy_protocol"]
        ]
    elif split_name == "clean_dedup":
        gal = [r for r in records if r["split"] == "gallery" and r["in_legacy_protocol"]]
        qry = [
            r
            for r in records
            if r["split"] in ("query", "impostor_query")
            and r["in_legacy_protocol"]
            and r["duplicate_of"] is None
        ]
    elif split_name == "callie_enrolled":
        gal = [
            r
            for r in records
            if r["split"] == "gallery"
            and (r["in_legacy_protocol"] or r["identity"] == "callie")
        ]
        qry = [
            r
            for r in records
            if r["split"] in ("query", "impostor_query") and r["in_legacy_protocol"]
        ]
    else:
        raise ValueError(f"Unknown split_name: {split_name}")

    gallery_pets = sorted({r["identity"] for r in gal})
    ident_locs: dict[str, str] = {}
    for r in gal:
        if r["location"]:
            ident_locs[r["identity"]] = r["location"].strip().lower()

    return DatasetSplit(
        name=split_name,
        gallery_records=gal,
        query_records=qry,
        gallery_pets=gallery_pets,
        gallery_pet_locs=ident_locs,
        ident_locs=ident_locs,
    )


def image_abs_path(record: dict[str, Any]) -> Path:
    return UK_PETS_DIR / record["rel_path"]


def _sweep_open_set(
    nn_sim: np.ndarray,
    nn_ident: np.ndarray,
    q_ident: np.ndarray,
    is_genuine: np.ndarray,
    detected: np.ndarray,
) -> dict[str, Any]:
    """Compute open-set threshold sweep metrics matching experiments/evaluate.py."""
    correct = nn_ident == q_ident
    valid_sims = nn_sim[detected]
    if len(valid_sims) == 0:
        return {
            "best_f1": 0.0,
            "best_threshold": 0.0,
            "best_precision": 0.0,
            "best_recall": 0.0,
            "recall_at_far5": 0.0,
            "recall_at_p90": 0.0,
            "far_at_best_f1": 0.0,
        }

    lo = float(np.min(valid_sims)) - 1e-4
    hi = float(np.max(valid_sims)) + 1e-4
    unique_th = np.unique(valid_sims)
    grid = np.linspace(lo, hi, 200)
    thresholds = np.unique(np.concatenate([unique_th, grid, [0.73]]))

    n_gen = int(is_genuine.sum())
    n_imp = int((~is_genuine).sum())

    best_f1 = -1.0
    best_th = 0.0
    best_p = 0.0
    best_r = 0.0
    best_far = 1.0
    recall_at_far5 = 0.0
    recall_at_p90 = 0.0

    for th in thresholds:
        acc = detected & (nn_sim >= th)
        tp = int(np.sum(acc & is_genuine & correct))
        fp = int(np.sum(acc & ~(is_genuine & correct)))
        fn = int(np.sum(is_genuine & ~(acc & correct)))
        p = tp / (tp + fp) if (tp + fp) > 0 else 1.0
        r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
        far = float(np.sum(acc & ~is_genuine) / n_imp) if n_imp > 0 else 0.0

        if f1 > best_f1:
            best_f1 = f1
            best_th = float(th)
            best_p = float(p)
            best_r = float(r)
            best_far = far
        if far <= 0.05 and r > recall_at_far5:
            recall_at_far5 = float(r)
        if p >= 0.90 and tp > 0 and r > recall_at_p90:
            recall_at_p90 = float(r)

    return {
        "best_f1": float(best_f1),
        "best_threshold": float(best_th),
        "best_precision": float(best_p),
        "best_recall": float(best_r),
        "far_at_best_f1": float(best_far),
        "recall_at_far5": float(recall_at_far5),
        "recall_at_p90": float(recall_at_p90),
    }


def _metrics_at_threshold(
    nn_sim: np.ndarray,
    nn_ident: np.ndarray,
    q_ident: np.ndarray,
    is_genuine: np.ndarray,
    detected: np.ndarray,
    threshold: float,
) -> dict[str, float]:
    correct = nn_ident == q_ident
    acc = detected & (nn_sim >= threshold)
    tp = int(np.sum(acc & is_genuine & correct))
    fp = int(np.sum(acc & ~(is_genuine & correct)))
    fn = int(np.sum(is_genuine & ~(acc & correct)))
    n_imp = int((~is_genuine).sum())
    p = tp / (tp + fp) if (tp + fp) > 0 else 1.0
    r = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * p * r / (p + r) if (p + r) > 0 else 0.0
    far = float(np.sum(acc & ~is_genuine) / n_imp) if n_imp > 0 else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": float(p),
        "recall": float(r),
        "f1": float(f1),
        "impostor_far": far,
    }


def evaluate_pet_score_matrix(
    run_name: str,
    sim_matrix: np.ndarray,
    split: DatasetSplit,
    detected_mask: np.ndarray,
    latency_ms: float | None = None,
    cosine_073_comparable: bool = True,
) -> dict[str, Any]:
    """Evaluate a (n_queries, n_gallery_pets) similarity matrix against split."""
    q_ident = np.array([r["identity"] for r in split.query_records])
    g_pets = np.array(split.gallery_pets)
    gallery_set = set(split.gallery_pets)
    is_genuine = np.array([qi in gallery_set for qi in q_ident])

    n_q = len(q_ident)
    assert sim_matrix.shape == (n_q, len(g_pets))
    assert detected_mask.shape == (n_q,)

    # Replace non-finite values on undetected rows safely
    safe_sim = np.where(np.isfinite(sim_matrix), sim_matrix, -1e9)
    nn_idx = safe_sim.argmax(axis=1)
    nn_sim = safe_sim[np.arange(n_q), nn_idx]
    nn_ident = g_pets[nn_idx]

    # Genuine vs Impostor distributions (detected queries)
    gen_det, imp_det = [], []
    gen_e2e, imp_e2e = [], []
    for i in range(n_q):
        if is_genuine[i]:
            g_idx = int(np.where(g_pets == q_ident[i])[0][0])
            s_val = float(safe_sim[i, g_idx]) if detected_mask[i] else -1.0
            gen_e2e.append(s_val)
            if detected_mask[i]:
                gen_det.append(float(safe_sim[i, g_idx]))
        else:
            s_val = float(safe_sim[i].max()) if detected_mask[i] else -1.0
            imp_e2e.append(s_val)
            if detected_mask[i]:
                imp_det.append(float(safe_sim[i].max()))

    gen_imp_gap_det = (
        float(np.median(gen_det) - np.median(imp_det)) if (gen_det and imp_det) else 0.0
    )

    # Open-set ROC-AUC (E2E): positive = genuine & rank1 correct
    y_open = (is_genuine & (nn_ident == q_ident) & detected_mask).astype(int)
    s_open = np.where(detected_mask, nn_sim, float(np.min(nn_sim[detected_mask])) - 1.0 if detected_mask.any() else -1.0)
    e2e_roc_auc = float(roc_auc_score(y_open, s_open)) if len(np.unique(y_open)) > 1 else 0.0

    # Genuine same-pet vs Impostor max-pet AUC (E2E)
    y_ver = np.array([1] * len(gen_e2e) + [0] * len(imp_e2e))
    s_ver = np.array(gen_e2e + imp_e2e, dtype=np.float64)
    gen_imp_auc = float(roc_auc_score(y_ver, s_ver)) if len(np.unique(y_ver)) > 1 else 0.0

    # E2E sweep over all queries
    e2e_sweep = _sweep_open_set(nn_sim, nn_ident, q_ident, is_genuine, detected_mask)
    closed_rank1 = float(
        np.sum(detected_mask & is_genuine & (nn_ident == q_ident)) / max(1, int(is_genuine.sum()))
    )

    # Detected-only sweep (for direct apples-to-apples with docs/assets/eval_summary.json)
    det_idx = np.where(detected_mask)[0]
    det_sweep = _sweep_open_set(
        nn_sim[det_idx],
        nn_ident[det_idx],
        q_ident[det_idx],
        is_genuine[det_idx],
        np.ones(len(det_idx), dtype=bool),
    )

    at_027_e2e = (
        _metrics_at_threshold(nn_sim, nn_ident, q_ident, is_genuine, detected_mask, 0.73)
        if cosine_073_comparable
        else None
    )
    at_027_det = (
        _metrics_at_threshold(
            nn_sim[det_idx],
            nn_ident[det_idx],
            q_ident[det_idx],
            is_genuine[det_idx],
            np.ones(len(det_idx), dtype=bool),
            0.73,
        )
        if cosine_073_comparable
        else None
    )

    # Per-identity recall at E2E best_threshold (and @0.73 if applicable)
    th_best = e2e_sweep["best_threshold"]
    per_id_best: dict[str, list[int]] = {}
    per_id_027: dict[str, list[int]] = {}
    for ident in sorted({qi for qi in q_ident if qi in gallery_set}):
        m = q_ident == ident
        hits_best = int(np.sum(detected_mask[m] & (nn_sim[m] >= th_best) & (nn_ident[m] == ident)))
        per_id_best[ident] = [hits_best, int(m.sum())]
        if cosine_073_comparable:
            hits_27 = int(np.sum(detected_mask[m] & (nn_sim[m] >= 0.73) & (nn_ident[m] == ident)))
            per_id_027[ident] = [hits_27, int(m.sum())]

    recalls_best = [v[0] / v[1] for v in per_id_best.values() if v[1] > 0]
    hard_pets_best = {
        p: round(per_id_best[p][0] / per_id_best[p][1], 4)
        for p in HARD_PETS
        if p in per_id_best and per_id_best[p][1] > 0
    }

    # Region-gated evaluation (identical logic to experiments/evaluate.py)
    g_locs = np.array([split.gallery_pet_locs.get(p, "") for p in g_pets])
    geo_nn_sim = np.full(n_q, -1e9, dtype=np.float64)
    geo_nn_ident = np.array([""] * n_q, dtype=object)
    geo_det = np.zeros(n_q, dtype=bool)
    for i in range(n_q):
        if not detected_mask[i]:
            continue
        qloc = split.ident_locs.get(q_ident[i], "")
        cand = np.where(g_locs == qloc)[0] if qloc else np.arange(len(g_pets))
        if len(cand) == 0:
            continue
        sub = safe_sim[i, cand]
        j = int(sub.argmax())
        geo_nn_sim[i] = sub[j]
        geo_nn_ident[i] = g_pets[cand[j]]
        geo_det[i] = True

    geo_e2e_sweep = _sweep_open_set(geo_nn_sim, geo_nn_ident, q_ident, is_genuine, geo_det)
    geo_at_027_det = (
        _metrics_at_threshold(
            geo_nn_sim[det_idx],
            geo_nn_ident[det_idx],
            q_ident[det_idx],
            is_genuine[det_idx],
            geo_det[det_idx],
            0.73,
        )
        if cosine_073_comparable
        else None
    )

    return {
        "run_name": run_name,
        "split": split.name,
        "n_query": n_q,
        "n_detected": int(detected_mask.sum()),
        "detected_rate": float(detected_mask.mean()),
        "n_genuine": int(is_genuine.sum()),
        "n_impostor": int((~is_genuine).sum()),
        "closed_rank1": closed_rank1,
        "e2e_best_f1": e2e_sweep["best_f1"],
        "e2e_best_threshold": e2e_sweep["best_threshold"],
        "e2e_best_precision": e2e_sweep["best_precision"],
        "e2e_best_recall": e2e_sweep["best_recall"],
        "e2e_far_at_best_f1": e2e_sweep["far_at_best_f1"],
        "e2e_recall_at_far5": e2e_sweep["recall_at_far5"],
        "e2e_recall_at_p90": e2e_sweep["recall_at_p90"],
        "e2e_roc_auc": e2e_roc_auc,
        "gen_imp_auc": gen_imp_auc,
        "gen_median_det": float(np.median(gen_det)) if gen_det else 0.0,
        "imp_median_det": float(np.median(imp_det)) if imp_det else 0.0,
        "gen_imp_gap_det": gen_imp_gap_det,
        "det_best_f1": det_sweep["best_f1"],
        "det_best_threshold": det_sweep["best_threshold"],
        "at_027_e2e": at_027_e2e,
        "at_027_det": at_027_det,
        "geo_e2e_best_f1": geo_e2e_sweep["best_f1"],
        "geo_e2e_best_precision": geo_e2e_sweep["best_precision"],
        "geo_e2e_best_recall": geo_e2e_sweep["best_recall"],
        "geo_at_027_det": geo_at_027_det,
        "worst_pet_recall": float(min(recalls_best)) if recalls_best else 0.0,
        "per_identity_best": per_id_best,
        "per_identity_027": per_id_027,
        "hard_pets_best": hard_pets_best,
        "latency_ms": latency_ms,
    }


def evaluate_legacy_baseline(split_name: str = "legacy_153") -> dict[str, Any]:
    """Recompute Rung 0 directly from data/legacy_baseline/{eval_data.npz,eval_meta.json}."""
    split = get_split(split_name)
    d = np.load(LEGACY_BASELINE_DIR / "eval_data.npz")
    Q, G = d["query"], d["gallery"]
    meta = json.loads((LEGACY_BASELINE_DIR / "eval_meta.json").read_text())

    norm = lambda s: (s or "").strip().lower()
    gal_meta = meta["gallery"]
    g_name = np.array([norm(m["name"]) for m in gal_meta])
    named = g_name != ""
    G, g_name = G[named], g_name[named]

    # Map each legacy record filename -> (status, emb_idx)
    by_basename: dict[str, dict[str, Any]] = {}
    for rec in meta["records"]:
        by_basename[Path(rec["file"]).name] = rec

    n_q = len(split.query_records)
    n_p = len(split.gallery_pets)
    sim_matrix = np.full((n_q, n_p), -1e9, dtype=np.float64)
    detected_mask = np.zeros(n_q, dtype=bool)

    for i, qr in enumerate(split.query_records):
        fname = Path(qr["rel_path"]).name
        rec = by_basename.get(fname)
        if rec is None or rec["status"] != "ok":
            continue
        detected_mask[i] = True
        q_emb = Q[rec["emb_idx"]]
        sims = G @ q_emb
        for j, pet in enumerate(split.gallery_pets):
            mask = g_name == pet
            if mask.any():
                sim_matrix[i, j] = float(sims[mask].max())

    return evaluate_pet_score_matrix(
        run_name="R0_legacy_streamlit_baseline",
        sim_matrix=sim_matrix,
        split=split,
        detected_mask=detected_mask,
        latency_ms=1100.0,
        cosine_073_comparable=True,
    )
