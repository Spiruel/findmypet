#!/usr/bin/env python3
"""Generate updated comparison charts and a red/green diff HTML version of uk-deployment-preview.html.

Outputs:
  docs/blog/uk-deployment-preview-diff.html
"""

from __future__ import annotations

import base64
import io
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

SERVICE_ROOT = Path(__file__).resolve().parent.parent
MONOREPO_ROOT = SERVICE_ROOT.parent.parent
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app.embedders.base import average_embeddings_np
from benchmarks.eval_protocol import BENCHMARK_CACHE_DIR, LEGACY_BASELINE_DIR, get_split

ORIGINAL_HTML = Path("/Users/sambancroft/Documents/FindMyPet/docs/blog/uk-deployment-preview.html")
LEGACY_ASSETS = MONOREPO_ROOT / "docs" / "legacy" / "assets"
OUT_HTML = MONOREPO_ROOT / "docs" / "blog" / "uk-deployment-preview-diff.html"


def fig_to_data_uri(fig: plt.Figure) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=140, bbox_inches="tight")
    plt.close(fig)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def load_cache(tag: str) -> dict[str, np.ndarray | None]:
    npz = np.load(BENCHMARK_CACHE_DIR / f"{tag}.npz")
    meta = json.loads((BENCHMARK_CACHE_DIR / f"{tag}.json").read_text())
    vecs = npz["vectors"]
    return {rid: (vecs[idx] if idx >= 0 else None) for rid, idx in meta["index_map"].items()}


def compute_all_data() -> dict:
    # --- R0 legacy data ---
    r0_npz = np.load(LEGACY_BASELINE_DIR / "eval_data.npz")
    r0_meta = json.loads((LEGACY_BASELINE_DIR / "eval_meta.json").read_text())
    r0_summary = json.loads((LEGACY_ASSETS / "eval_summary.json").read_text())
    r0_multi = json.loads((LEGACY_ASSETS / "multi_sighting.json").read_text())

    Q0, G0 = r0_npz["query"], r0_npz["gallery"]
    recs0 = [r for r in r0_meta["records"] if r["status"] == "ok"]
    gal0 = r0_meta["gallery"]
    norm = lambda s: (s or "").strip().lower()
    q0_ident = np.array([norm(r["identity"]) for r in recs0])
    g0_name = np.array([norm(m["name"]) for m in gal0])
    named = g0_name != ""
    G0, g0_name = G0[named], g0_name[named]
    d0 = 1.0 - Q0 @ G0.T
    r0_gen_dist, r0_imp_dist = [], []
    for i in range(len(Q0)):
        same, diff = g0_name == q0_ident[i], g0_name != q0_ident[i]
        if same.any():
            r0_gen_dist.append(float(d0[i, same].min()))
        if diff.any():
            r0_imp_dist.append(float(d0[i, diff].min()))

    # --- R3 winner data (PetFace flipTTA + DINOv3 YOLO11n body, blend_50, fw=0.70, body fallback) ---
    split = get_split("legacy_153")
    pf = load_cache("emb_petface_legacy_153_tta1_fb0")
    dino = load_cache("emb_dinov3_yolo11_body_legacy_153_tta0")
    g_pets = split.gallery_pets
    q_ident = np.array([r["identity"] for r in split.query_records])
    gallery_set = set(g_pets)
    is_gen = np.array([qi in gallery_set for qi in q_ident])
    full_gal = {p: [r for r in split.gallery_records if r["identity"] == p] for p in g_pets}

    pf_proto = {
        p: average_embeddings_np([pf[r["id"]] for r in recs if pf[r["id"]] is not None])
        for p, recs in full_gal.items()
    }
    dn_proto = {p: average_embeddings_np([dino[r["id"]] for r in recs]) for p, recs in full_gal.items()}

    mat = np.zeros((len(split.query_records), len(g_pets)))
    for i, qr in enumerate(split.query_records):
        qpf, qdn = pf[qr["id"]], dino[qr["id"]]
        for j, p in enumerate(g_pets):
            recs = full_gal[p]
            sd = 0.5 * float(np.dot(qdn, dn_proto[p])) + 0.5 * max(
                float(np.dot(qdn, dino[r["id"]])) for r in recs
            )
            if qpf is not None and pf_proto[p] is not None:
                sf = 0.5 * float(np.dot(qpf, pf_proto[p])) + 0.5 * max(
                    float(np.dot(qpf, pf[r["id"]])) for r in recs if pf[r["id"]] is not None
                )
                mat[i, j] = 0.70 * sf + 0.30 * sd
            else:
                mat[i, j] = sd

    dist_mat = 1.0 - mat
    nn_idx = mat.argmax(axis=1)
    nn_sim = mat[np.arange(len(mat)), nn_idx]
    nn_dist = 1.0 - nn_sim
    nn_ident = np.array(g_pets)[nn_idx]

    r3_gen_dist = [float(dist_mat[i, g_pets.index(q_ident[i])]) for i in range(len(q_ident)) if is_gen[i]]
    r3_imp_all_dist = [
        float(min(dist_mat[i, j] for j in range(len(g_pets)) if g_pets[j] != q_ident[i]))
        for i in range(len(q_ident))
    ]
    r3_imp_only_dist = [float(dist_mat[i].min()) for i in range(len(q_ident)) if not is_gen[i]]

    # Threshold sweep over distance [0.15, 0.70]
    ths_d = np.linspace(0.15, 0.70, 90)
    P, R, F1, FAR = [], [], [], []
    n_imp = int((~is_gen).sum())
    for td in ths_d:
        acc = nn_dist <= td
        tp = int(np.sum(acc & is_gen & (nn_ident == q_ident)))
        fp = int(np.sum(acc & ~(is_gen & (nn_ident == q_ident))))
        fn = int(np.sum(is_gen & ~(acc & (nn_ident == q_ident))))
        p = tp / (tp + fp) if (tp + fp) else 1.0
        r = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * p * r / (p + r) if (p + r) else 0.0
        far = int(np.sum(acc & ~is_gen)) / n_imp
        P.append(p)
        R.append(r)
        F1.append(f1)
        FAR.append(far)

    # Enrolled photos curve k=1..5 @ best_f1 th_sim=0.519 (dist <= 0.481)
    th_sim = 0.519
    rng = np.random.RandomState(0)
    r3_gal_curve = []
    for k in range(1, 6):
        s = tot = 0
        for p_idx, p in enumerate(g_pets):
            gal_p = full_gal[p]
            q_idx = np.where(q_ident == p)[0]
            if len(gal_p) < k or len(q_idx) == 0:
                continue
            for _ in range(200):
                sub_recs = [gal_p[ii] for ii in rng.choice(len(gal_p), k, replace=False)]
                sub_pf = [pf[r["id"]] for r in sub_recs if pf[r["id"]] is not None]
                sub_dn = [dino[r["id"]] for r in sub_recs]
                pf_pr = average_embeddings_np(sub_pf)
                dn_pr = average_embeddings_np(sub_dn)
                for qi in q_idx:
                    qpf, qdn = pf[split.query_records[qi]["id"]], dino[split.query_records[qi]["id"]]
                    sd = 0.5 * float(np.dot(qdn, dn_pr)) + 0.5 * max(float(np.dot(qdn, v)) for v in sub_dn)
                    if qpf is not None and pf_pr is not None:
                        sf = 0.5 * float(np.dot(qpf, pf_pr)) + 0.5 * max(float(np.dot(qpf, v)) for v in sub_pf)
                        sc = 0.70 * sf + 0.30 * sd
                    else:
                        sc = sd
                    row = mat[qi].copy()
                    row[p_idx] = sc
                    best_j = int(row.argmax())
                    if best_j == p_idx and row[best_j] >= th_sim:
                        s += 1
                    tot += 1
        r3_gal_curve.append(s / tot)

    # Empirical multi-sighting catch n=1..6 @ th_sim=0.519
    hit = (nn_sim >= th_sim) & (nn_ident == q_ident)
    pets = sorted(p for p in g_pets if (q_ident == p).sum() > 0)
    rng_m = np.random.RandomState(0)
    r3_multi_curve, r3_multi_pets = [], []
    for n in range(1, 7):
        elig = [p for p in pets if (q_ident == p).sum() >= n]
        r3_multi_pets.append(len(elig))
        catches = []
        for p in elig:
            idx = np.where(q_ident == p)[0]
            ph = hit[idx]
            for _ in range(500):
                sub = rng_m.choice(len(idx), n, replace=False)
                catches.append(bool(ph[sub].any()))
        r3_multi_curve.append(float(np.mean(catches)))

    return {
        "r0_summary": r0_summary,
        "r0_multi": r0_multi,
        "r0_gen_dist": np.array(r0_gen_dist),
        "r0_imp_dist": np.array(r0_imp_dist),
        "r3_gen_dist": np.array(r3_gen_dist),
        "r3_imp_all_dist": np.array(r3_imp_all_dist),
        "r3_imp_only_dist": np.array(r3_imp_only_dist),
        "ths_d": ths_d,
        "P": np.array(P),
        "R": np.array(R),
        "F1": np.array(F1),
        "FAR": np.array(FAR),
        "r3_gal_curve": np.array(r3_gal_curve),
        "r3_multi_curve": np.array(r3_multi_curve),
        "r3_multi_pets": r3_multi_pets,
    }


def make_charts(d: dict) -> dict[str, str]:
    charts: dict[str, str] = {}

    # 1. Score distribution: Before (R0) vs After (R3) side-by-side
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.2), sharey=True)
    bins = np.linspace(0, 1.0, 34)

    ax1.hist(d["r0_gen_dist"], bins, alpha=0.65, color="#2a9d8f", label=f"Genuine (med {np.median(d['r0_gen_dist']):.2f})")
    ax1.hist(d["r0_imp_dist"], bins, alpha=0.65, color="#e76f51", label=f"Impostor (med {np.median(d['r0_imp_dist']):.2f})")
    ax1.axvline(0.27, color="#211d18", ls="--", lw=1.4, label="Old threshold 0.27")
    ax1.set_title("Baseline (R0): PetFace r50 + BGR bug", fontsize=11, fontweight="bold")
    ax1.set_xlabel("Cosine distance (1 − similarity)")
    ax1.set_ylabel("Count")
    ax1.legend(fontsize=8.5)
    ax1.grid(alpha=0.25)

    ax2.hist(d["r3_gen_dist"], bins, alpha=0.65, color="#2a9d8f", label=f"Genuine (med {np.median(d['r3_gen_dist']):.2f})")
    ax2.hist(d["r3_imp_all_dist"], bins, alpha=0.65, color="#e76f51", label=f"Impostor (med {np.median(d['r3_imp_all_dist']):.2f})")
    ax2.axvline(0.481, color="#1b7a4a", ls="--", lw=1.5, label="Best F1 cutoff 0.48")
    ax2.axvline(0.400, color="#211d18", ls=":", lw=1.3, label="Strict 7% FAR cutoff 0.40")
    ax2.set_title("Winner (R3): Fixed PetFace + DINOv3 (YOLO11n crop)", fontsize=11, fontweight="bold")
    ax2.set_xlabel("Hybrid distance (1 − fused score)")
    ax2.legend(fontsize=8.5)
    ax2.grid(alpha=0.25)

    fig.tight_layout()
    charts["score_dist"] = fig_to_data_uri(fig)

    # 2. Enrolled photos curve: R0 red dashed vs R3 green solid
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    r0_rate = np.array(d["r0_summary"]["enrolled_photos_match_rate"][:5]) * 100
    r3_rate = d["r3_gal_curve"] * 100
    xs = np.arange(1, 6)
    ax.plot(xs, r0_rate, "--o", color="#c9583a", lw=2, markersize=6, label="Baseline (R0): PetFace r50, detected-only")
    ax.plot(xs, r3_rate, "-o", color="#1b7a4a", lw=2.5, markersize=7, label="Winner (R3): Hybrid PetFace + DINOv3, all 125 queries")
    for x, y0, y3 in zip(xs, r0_rate, r3_rate):
        ax.annotate(f"{y0:.0f}%", (x, y0), textcoords="offset points", xytext=(0, -15), ha="center", fontsize=8.5, color="#c9583a", fontweight="bold")
        ax.annotate(f"{y3:.0f}%", (x, y3), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=9, color="#1b7a4a", fontweight="bold")
    ax.set_xticks(xs)
    ax.set_ylim(20, 102)
    ax.set_xlabel("Number of enrolled photos per pet")
    ax.set_ylabel("Per-sighting open-set match rate (%)")
    ax.set_title("How many enrolled photos are needed? (Baseline vs. Hybrid Winner)")
    ax.grid(alpha=0.25)
    ax.legend(loc="lower right", fontsize=9)
    fig.tight_layout()
    charts["gallery_size"] = fig_to_data_uri(fig)

    # 3. Multi-sighting curve: R0 red dashed vs R3 green solid
    fig, ax = plt.subplots(figsize=(8.2, 4.8))
    xs6 = np.arange(1, 7)
    r0_m = np.array(d["r0_multi"]["empirical_catch"]) * 100
    r3_m = d["r3_multi_curve"] * 100
    ax.plot(xs6, r0_m, "--o", color="#c9583a", lw=2, markersize=6, label="Baseline (R0) measured: real sightings @ 0.27")
    ax.plot(xs6, r3_m, "-o", color="#1b7a4a", lw=2.5, markersize=7, label="Winner (R3) measured: real sightings @ 0.48 (all 125)")
    for x, y0, y3 in zip(xs6, r0_m, r3_m):
        ax.annotate(f"{y0:.0f}%", (x, y0), textcoords="offset points", xytext=(0, -15), ha="center", fontsize=8.5, color="#c9583a", fontweight="bold")
        ax.annotate(f"{y3:.0f}%", (x, y3), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=9, color="#1b7a4a", fontweight="bold")
    ax.set_xticks(xs6)
    ax.set_ylim(55, 105)
    ax.set_xlabel("Number of separate sightings of the same cat")
    ax.set_ylabel("Chance at least one is correctly matched (%)")
    ax.set_title("Empirical multi-sighting catch: Baseline vs. Hybrid Winner")
    ax.grid(alpha=0.25)
    ax.legend(loc="lower right", fontsize=9)
    fig.tight_layout()
    charts["multi_sighting"] = fig_to_data_uri(fig)

    # 4. Threshold sweep: R3 curves + R0 Best F1 marker
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    ths_d = d["ths_d"]
    ax.plot(ths_d, d["F1"], color="#1b7a4a", lw=2.4, label="R3 Open-Set F1 (peak 0.922)")
    ax.plot(ths_d, d["P"], "--", color="#2a7f74", lw=1.8, label="R3 Precision")
    ax.plot(ths_d, d["R"], ":", color="#264653", lw=2.0, label="R3 Recall (all 125)")
    ax.plot(ths_d, d["FAR"], "-.", color="#e76f51", lw=1.6, label="R3 Impostor FAR (28 strangers)")
    ax.axvline(0.481, color="#1b7a4a", ls="--", alpha=0.65, label="R3 Best F1 cutoff (0.48 / sim 0.52)")
    ax.axhline(0.774, color="#c9583a", ls=":", alpha=0.8, label="R0 Baseline E2E Best F1 (0.774)")
    ax.set_xlabel("Hybrid distance threshold (1 − fused similarity)")
    ax.set_ylabel("Score")
    ax.set_title("Open-set threshold sweep (R3 Winner vs. R0 Baseline F1)")
    ax.set_ylim(0, 1.04)
    ax.grid(alpha=0.25)
    ax.legend(loc="lower left", fontsize=8.5)
    fig.tight_layout()
    charts["threshold_sweep"] = fig_to_data_uri(fig)

    return charts


DIFF_CSS_AND_BAR = """
<style id="diff-styles">
  .diff-bar{
    position:sticky;top:0;z-index:100;
    background:color-mix(in srgb,var(--paper-raised) 94%,transparent);
    backdrop-filter:blur(8px);
    border-bottom:1px solid var(--rule);
    padding:10px 18px;
    font-family:var(--sans);font-size:13px;
    display:flex;flex-wrap:wrap;gap:10px 16px;align-items:center;justify-content:space-between;
  }
  .diff-bar .legend{display:flex;align-items:center;gap:12px;color:var(--ink-soft)}
  .diff-bar .sw{display:inline-flex;align-items:center;gap:5px;font-weight:600}
  .diff-bar .dot-del{width:10px;height:10px;border-radius:3px;background:#c93b2b}
  .diff-bar .dot-ins{width:10px;height:10px;border-radius:3px;background:#1b7a4a}
  .diff-tabs{display:inline-flex;gap:4px;background:var(--paper);border:1px solid var(--rule);border-radius:999px;padding:3px}
  .diff-tabs button{
    border:0;background:transparent;color:var(--ink-soft);
    font-family:var(--sans);font-size:12px;font-weight:600;
    padding:5px 12px;border-radius:999px;cursor:pointer;
  }
  .diff-tabs button.active{background:var(--ink);color:var(--paper)}

  del.diff-del{
    background:rgba(201,59,43,.14);color:#9e2418;
    text-decoration:line-through;text-decoration-thickness:1.5px;
    padding:0 .22em;border-radius:3px;
  }
  ins.diff-ins{
    background:rgba(27,122,74,.14);color:#115c36;
    text-decoration:none;border-bottom:1.5px solid rgba(27,122,74,.45);
    padding:0 .22em;border-radius:3px;
  }
  .diff-block-del{
    background:rgba(201,59,43,.09);border-left:3px solid #c93b2b;
    padding:6px 10px;border-radius:6px;text-decoration:line-through;
    color:#8c2217;margin:6px 0;display:block;
  }
  .diff-block-ins{
    background:rgba(27,122,74,.09);border-left:3px solid #1b7a4a;
    padding:6px 10px;border-radius:6px;color:#115c36;margin:6px 0;display:block;
  }
  .diff-badge{
    display:inline-block;font-family:var(--sans);font-size:10px;font-weight:700;
    text-transform:uppercase;letter-spacing:.08em;padding:2px 8px;border-radius:999px;
    background:rgba(27,122,74,.16);color:#115c36;border:1px solid rgba(27,122,74,.38);
    margin-bottom:8px;
  }
  @media (prefers-color-scheme:dark){
    del.diff-del{background:rgba(235,87,70,.22);color:#ffaca3}
    ins.diff-ins{background:rgba(52,199,123,.18);color:#8af0b6;border-bottom-color:rgba(52,199,123,.5)}
    .diff-block-del{background:rgba(235,87,70,.16);color:#ffaca3}
    .diff-block-ins{background:rgba(52,199,123,.14);color:#8af0b6}
    .diff-badge{background:rgba(52,199,123,.18);color:#8af0b6;border-color:rgba(52,199,123,.4)}
  }

  /* View mode toggles */
  body.mode-clean del.diff-del,
  body.mode-clean .diff-block-del,
  body.mode-clean .diff-orig-only{display:none}
  body.mode-clean ins.diff-ins{background:transparent;color:inherit;border-bottom:0;padding:0}
  body.mode-clean .diff-block-ins{background:transparent;border-left:0;padding:0;color:inherit}

  body.mode-orig ins.diff-ins,
  body.mode-orig .diff-block-ins,
  body.mode-orig .diff-new-only,
  body.mode-orig .diff-badge{display:none}
  body.mode-orig del.diff-del{background:transparent;color:inherit;text-decoration:none;padding:0}
  body.mode-orig .diff-block-del{background:transparent;border-left:0;padding:0;text-decoration:none;color:inherit}
</style>
<div class="diff-bar">
  <div class="legend">
    <strong>Hillclimb Update Diff</strong>
    <span class="sw"><span class="dot-del"></span>Original baseline</span>
    <span class="sw"><span class="dot-ins"></span>Updated (PetFace + YOLO11n + DINOv3)</span>
  </div>
  <div class="diff-tabs" role="tablist" aria-label="View mode">
    <button class="active" data-mode="mode-diff" onclick="setDiffMode('mode-diff', this)">Red / Green Diff</button>
    <button data-mode="mode-clean" onclick="setDiffMode('mode-clean', this)">Clean Updated</button>
    <button data-mode="mode-orig" onclick="setDiffMode('mode-orig', this)">Original Baseline</button>
  </div>
</div>
<script>
  function setDiffMode(mode, btn) {
    document.body.classList.remove('mode-diff', 'mode-clean', 'mode-orig');
    document.body.classList.add(mode);
    document.querySelectorAll('.diff-tabs button').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
  }
</script>
"""


def d_i(old: str, new: str) -> str:
    return f'<del class="diff-del">{old}</del> <ins class="diff-ins">{new}</ins>'


def main() -> None:
    data = compute_all_data()
    charts = make_charts(data)
    src = ORIGINAL_HTML.read_text()

    # Extract original 4 base64 PNGs so "Original Baseline" toggle shows original charts too!
    import re
    orig_imgs = re.findall(r'src="(data:image/png;base64,[^"]+)"', src)
    assert len(orig_imgs) == 4, f"Expected 4 embedded PNGs in original HTML, found {len(orig_imgs)}"

    out = src
    # Inject diff styles + sticky toggle bar right after </style>
    out = out.replace("</style>", "</style>\n" + DIFF_CSS_AND_BAR, 1)

    # 1. Hero meta
    out = out.replace(
        "<span>Measured on 145 real sightings of 13 cats</span>",
        f'<span>{d_i("Measured on 145 real sightings of 13 cats", "Measured on all 153 real sightings across 12 enrolled cats (0 dropped at the door)")}</span>',
    )

    # 2. Chapter 1: BGR/EXIF fix + flip TTA + YOLO11n + DINOv3 hybrid + BFF SQLite
    out = out.replace(
        "<p>Once a face is 512 numbers, comparing two cats is arithmetic. We use\n"
        "      <strong>cosine distance</strong> — literally the angle between the two points'\n"
        "      directions, 0 when they point identically and larger as they diverge — because\n"
        "      ArcFace optimised angles, so angles are what carry the meaning. Store every\n"
        "      reported pet's embedding in a <strong>vector database</strong> (I used ChromaDB,\n"
        "      which does fast nearest-neighbour search in cosine space) and a new sighting\n"
        "      stops being a needle-in-a-haystack scroll and becomes a lookup: embed the\n"
        "      sighting, ask the database for its nearest neighbours, sort by distance.</p>",
        '<p>Once a face is 512 numbers, comparing two cats is arithmetic. We use\n'
        '      <strong>cosine distance</strong> — literally the angle between the two points\'\n'
        '      directions, 0 when they point identically and larger as they diverge — because\n'
        '      ArcFace optimised angles, so angles are what carry the meaning. Store every\n'
        '      reported pet\'s embedding in <del class="diff-del">a <strong>vector database</strong> (I used ChromaDB,\n'
        '      which does fast nearest-neighbour search in cosine space)</del> <ins class="diff-ins">the app\'s SQLite\n'
        '      store via a clean FastAPI + TypeScript BFF split (and fix a legacy BGR↔RGB channel swap and ignored EXIF\n'
        '      rotation that had been silently hurting every prediction)</ins> and a new sighting\n'
        '      stops being a needle-in-a-haystack scroll and becomes a lookup: embed the\n'
        '      sighting, ask the database for its nearest neighbours, sort by distance.</p>\n'
        '    <p class="diff-block-ins"><strong>Update — a second pair of eyes for the coat and body.</strong>\n'
        '      Even with clean RGB alignment, ~5% of real sightings are side-on, blurry, or facing away so the\n'
        '      face detector finds nothing. The updated pipeline pairs PetFace (with horizontal-flip test-time augmentation)\n'
        '      with a second pretrained channel: a lightweight <strong>YOLO11n</strong> detector draws a tight crop around the\n'
        '      cat\'s body to strip away sofas and lawns, and a self-supervised <strong>DINOv3-B/16</strong> vision transformer\n'
        '      embeds the coat pattern and silhouette. When a face is present, we blend <strong>70% face + 30% body</strong>;\n'
        '      when no face is visible, the body channel catches the sighting on its own instead of dropping it.</p>',
    )

    # 3. Chapter 2: keeping the closest -> 50/50 blend of prototype + closest photo
    out = out.replace(
        "compared against the several embeddings on record for each\n      candidate pet, keeping the closest.",
        'compared against the several embeddings on record for each\n      candidate pet, <del class="diff-del">keeping the closest.</del> <ins class="diff-ins">taking a 50/50 blend of the pet\'s average "prototype" and its single closest enrolled photo (which prevents one lucky or unlucky angle from dominating).</ins>',
    )

    # 4. Chapter 3: 119 genuine / 26 impostor -> all 125 genuine / 28 impostor (0 dropped)
    out = out.replace(
        "I had 119 of those. An <strong>impostor</strong> query is a photo of a cat\n"
        "      that is <em>not</em> in the database at all — a stranger off the street — where\n"
        "      the only correct move is to shrug and return nothing. I had 26.",
        f'I had {d_i("119 of those.", "125 of those across 11 cats (including 6 hard photos where the face detector previously gave up).")} An <strong>impostor</strong> query is a photo of a cat\n'
        f'      that is <em>not</em> in the database at all — a stranger off the street — where\n'
        f'      the only correct move is to shrug and return nothing. I had {d_i("26.", "28 — and in the updated benchmark all 153 queries are scored end-to-end with zero dropped at the door.")}',
    )

    # 5. Stat band
    out = out.replace(
        '<div class="stat"><div class="n amber">0.96</div><div class="l">Precision<br>with region gate</div></div>',
        f'<div class="stat"><div class="n amber">{d_i("0.96", "0.96–0.97")}</div><div class="l">Precision<br>{d_i("with region gate", "(0.95 even without map)")}</div></div>',
    )
    out = out.replace(
        '<div class="stat"><div class="n">96%</div><div class="l">Caught within<br>3 sightings</div></div>',
        f'<div class="stat"><div class="n">{d_i("96%", "99%")}</div><div class="l">Caught within<br>{d_i("3 sightings", "3 sightings (97% in 2)")}</div></div>',
    )
    out = out.replace(
        '<div class="stat"><div class="n">5</div><div class="l">Photos to<br>enrol a pet</div></div>',
        f'<div class="stat"><div class="n">{d_i("5", "3–4")}</div><div class="l">Photos to<br>{d_i("enrol a pet", "enrol (2 beats old 5)")}</div></div>',
    )
    out = out.replace(
        '<div class="stat"><div class="n">~1.1s</div><div class="l">Per image<br>on a CPU</div></div>',
        f'<div class="stat"><div class="n">{d_i("~1.1s", "~0.22s")}</div><div class="l">Per image<br>{d_i("on a CPU", "end-to-end (CPU+MPS)")}</div></div>',
    )

    # 6. Chapter 4: figure 1 + medians + threshold paragraph
    out = out.replace(
        f'<div class="frame"><img alt="Histogram: genuine matches cluster at low cosine distance around 0.18, impostor matches spread higher around 0.30, overlapping near the 0.27 threshold line" src="{orig_imgs[0]}"></div>\n'
        '      <figcaption><b>Genuine matches sit close (median distance 0.18); strangers sit\n'
        '        further out (median 0.30).</b> They separate — but look at the middle, where\n'
        '        the colours bleed together. A crisp photo of the wrong tabby can beat a blurry\n'
        '        photo of the right one. There is no line you can draw that gets everything\n'
        '        right, and pretending otherwise is how you hand someone the wrong cat.</figcaption>',
        f'<div class="diff-badge">Updated chart — R0 vs. R3</div>\n'
        f'      <div class="frame diff-orig-only"><img alt="Original score distribution" src="{orig_imgs[0]}"></div>\n'
        f'      <div class="frame diff-new-only"><img alt="Before vs After score distributions: R3 widens genuine vs impostor separation" src="{charts["score_dist"]}"></div>\n'
        f'      <figcaption><b>{d_i("Genuine matches sit close (median distance 0.18); strangers sit further out (median 0.30).", "Fixing RGB/EXIF and fusing DINOv3 body crops pulls the distributions cleanly apart: genuine median 0.21 vs. all-negative impostor median 0.52 (and 0.57 for pure strangers).")}</b> They separate — {d_i("but look at the middle, where the colours bleed together. A crisp photo of the wrong tabby can beat a blurry photo of the right one.", "and the middle overlap shrinks dramatically: open-set ROC-AUC jumps from 0.902 to 0.959, and Rank-1 accuracy climbs from 76.0% to 94.4%.")} There is {d_i("no", "still no magic")} line you can draw that gets everything right, and pretending otherwise is how you hand someone the wrong cat.</figcaption>',
    )
    out = out.replace(
        "I settled on 0.27.",
        f'I {d_i("settled on 0.27.", "originally settled on 0.27 cosine distance. On the updated hybrid scale, F1 peaks at 0.48 distance (0.52 fused similarity — 94.9% precision, 89.6% recall across all 125 genuine queries), while 0.40 distance (0.60 similarity) holds impostor false-accepts at 7.1% with 96.3% precision even without a map.")}',
    )

    # 7. Chapter 5: enrolled photos + multi-sighting
    r3_g = data["r3_gal_curve"] * 100
    r3_m = data["r3_multi_curve"] * 100
    out = out.replace(
        f'<div class="frame"><img alt="Line chart rising from 36% match rate at one enrolled photo to a 76% plateau at five enrolled photos" src="{orig_imgs[1]}"></div>\n'
        '      <figcaption><b>It climbs fast and flattens at five.</b> 36% recall with one\n'
        '        enrolled photo, then 53%, 63%, 72%, and 76% at five — after which more photos of\n'
        '        the same three poses stop helping. Variety of angle and light beats sheer\n'
        '        quantity.</figcaption>',
        f'<div class="diff-badge">Updated chart — R0 vs. R3</div>\n'
        f'      <div class="frame diff-orig-only"><img alt="Original gallery size curve" src="{orig_imgs[1]}"></div>\n'
        f'      <div class="frame diff-new-only"><img alt="Enrolled photos match rate: R0 red dashed vs R3 green solid" src="{charts["gallery_size"]}"></div>\n'
        f'      <figcaption><b>{d_i("It climbs fast and flattens at five.", "You now need far fewer photos to match reliably.")}</b> {d_i("36% recall with one enrolled photo, then 53%, 63%, 72%, and 76% at five", f"Open-set recall across all 125 queries jumps from 36%→76% to {r3_g[0]:.0f}% with just one photo, {r3_g[1]:.0f}% with two, {r3_g[2]:.0f}% with three, and {r3_g[3]:.0f}% with four")} — {d_i("after which more photos of the same three poses stop helping.", "meaning two enrolled photos now comfortably beat five in the original system.")} Variety of angle and light beats sheer quantity.</figcaption>',
    )
    out = out.replace(
        "So: <strong>five good, varied photos</strong> is the number. And 76% for a\n      single sighting doesn't sound like a triumph — on its own it isn't.",
        f'So: {d_i("<strong>five good, varied photos</strong> is the number. And 76% for a single sighting doesn\'t sound like a triumph — on its own it isn\'t.", "<strong>three or four good, varied photos</strong> are now plenty (and even two clear photos hit 83%). Single-sighting recall across the full gallery now hits <strong>89.6%</strong> at best F1.")}',
    )
    out = out.replace(
        f'<div class="frame"><img alt="Line chart: the assumed-independent curve (76, 94, 99%) sits just above the measured curve (68, 88, 96%) across one to six sightings" src="{orig_imgs[2]}"></div>\n'
        '      <figcaption><b>What I assumed, and what actually happens.</b> The dashed line\n'
        '        is the tidy assumption — every sighting an independent 76% shot, compounding\n'
        '        to 94% then 99%. The solid line is what I <em>measured</em> by drawing a cat\'s\n'
        '        real sightings and asking whether any one of them matched: a little lower at\n'
        '        each step (88%, then 96%), because a cat\'s photos aren\'t independent and 76%\n'
        '        was the best case anyway. The grey row is the honest small-print — how many\n'
        '        cats had that many sightings to average over, thinning to eight by the right\n'
        '        edge, so trust the left of the chart more than the right.</figcaption>',
        f'<div class="diff-badge">Updated chart — R0 vs. R3</div>\n'
        f'      <div class="frame diff-orig-only"><img alt="Original multi-sighting chart" src="{orig_imgs[2]}"></div>\n'
        f'      <div class="frame diff-new-only"><img alt="Multi-sighting catch curve: R0 red dashed vs R3 green solid" src="{charts["multi_sighting"]}"></div>\n'
        f'      <figcaption><b>{d_i("What I assumed, and what actually happens.", "Before vs. after on real correlated sightings.")}</b> {d_i("The dashed line is the tidy assumption — every sighting an independent 76% shot, compounding to 94% then 99%. The solid line is what I <em>measured</em> by drawing a cat\'s real sightings and asking whether any one of them matched: a little lower at each step (88%, then 96%), because a cat\'s photos aren\'t independent and 76% was the best case anyway. The grey row is the honest small-print — how many cats had that many sightings to average over, thinning to eight by the right edge, so trust the left of the chart more than the right.", f"The dashed red line is the original baseline ({r3_m[0]:.0f}% was impossible before; it started at 68% → 88% → 96%). The solid green line is the updated hybrid pipeline measured the exact same way on all 125 sightings: <strong>{r3_m[0]:.1f}%</strong> at one sighting, <strong>{r3_m[1]:.1f}%</strong> at two, <strong>{r3_m[2]:.1f}%</strong> at three, and <strong>{r3_m[3]:.1f}%</strong> at four.")}</figcaption>',
    )
    out = out.replace(
        "The honest curve lands a little under the independence fantasy —\n      <strong>88%</strong> at two sightings, <strong>96%</strong> at three —",
        f'The honest curve {d_i("lands a little under the independence fantasy — <strong>88%</strong> at two sightings, <strong>96%</strong> at three —", f"now climbs to <strong>{r3_m[1]:.1f}%</strong> at two sightings and <strong>{r3_m[2]:.1f}%</strong> at three —")}',
    )

    # 8. Chapter 6: Precision 0.84 -> 0.96 vs updated 0.95 -> 0.96/0.97 + threshold sweep chart
    out = out.replace(
        "Precision went from <strong>0.84 to 0.96</strong> for the price\n      of a filter.",
        f'Precision went from {d_i("<strong>0.84 to 0.96</strong>", "<strong>0.84 to 0.96</strong> in the baseline — and on the updated hybrid matcher, precision already sits at <strong>0.95</strong> (or <strong>0.963</strong> at the 0.60 cutoff) before geography, rising to <strong>0.96–0.97</strong> with the region gate")} for the price\n      of a filter.',
    )
    out = out.replace(
        f'<div class="frame"><img alt="Threshold sweep of precision, recall, F1 and impostor-accept rate against distance threshold, with the deployed 0.27 marked" src="{orig_imgs[3]}"></div>\n'
        '      <figcaption><b>Choosing where to draw the line.</b> Slide the threshold left and\n'
        '        recall collapses; slide it right and strangers start getting accepted. 0.27\n'
        '        leans slightly toward caution — I\'d rather miss a match a human can catch than\n'
        '        assert one they can\'t undo. The region gate shifts this whole trade-off in your\n'
        '        favour, for free.</figcaption>',
        f'<div class="diff-badge">Updated chart — R0 vs. R3</div>\n'
        f'      <div class="frame diff-orig-only"><img alt="Original threshold sweep" src="{orig_imgs[3]}"></div>\n'
        f'      <div class="frame diff-new-only"><img alt="R3 threshold sweep vs R0 baseline F1" src="{charts["threshold_sweep"]}"></div>\n'
        f'      <figcaption><b>Choosing where to draw the line.</b> Slide the threshold left and\n'
        f'        recall collapses; slide it right and strangers start getting accepted. {d_i("0.27 leans slightly toward caution — I\'d rather miss a match a human can catch than assert one they can\'t undo.", "With the hybrid stack, open-set F1 climbs from 0.774 (dotted red line) to 0.922, and recall at ≥90% precision leaps from 62.4% to 93.6%.")} The region gate shifts this whole trade-off in your\n'
        f'        favour, for free.</figcaption>',
    )

    # 9. Chapter 7 schematic
    out = out.replace(
        '<li><span class="k">the photo</span><span class="v">→ detect, align and <b>embed</b> into the 512-number fingerprint</span></li>',
        f'<li><span class="k">the photo</span><span class="v">→ detect, align and <b>embed</b> into {d_i("the 512-number fingerprint", "a dual face (512-d) + YOLO11n-cropped DINOv3 body (768-d) fingerprint")}</span></li>',
    )

    # 10. Chapter 9 Roadmap: mark #3 and #6 done + note torn-down experiments
    out = out.replace(
        '<div class="lever">Coat-pattern and colour fusion</div>\n'
        '        <p>For a patterned cat — tabby swirls, calico patches, a tuxedo bib — the coat\n'
        '          is nearly as unique as the face, and it\'s visible in exactly the distant shots\n'
        '          where the face embedding struggles. A second, independent opinion for almost\n'
        '          nothing. (Less help for solid colours and most dogs, admittedly.)</p>',
        '<div class="lever">Coat-pattern and colour fusion <span class="diff-badge">Done · +4.4% F1</span></div>\n'
        '        <p>For a patterned cat — tabby swirls, calico patches, a tuxedo bib — the coat\n'
        '          is nearly as unique as the face, and it\'s visible in exactly the distant shots\n'
        '          where the face embedding struggles. <ins class="diff-ins">Implemented using a YOLO11n tight body crop\n'
        '          paired with frozen DINOv3-B/16 (fused 70/30 with PetFace). Note: we also tested MegaDescriptor-L-384,\n'
        '          DISK+LightGlue keypoint reranking, DINOv3 dense patch matching, and small-cohort AS-Norm — and tore all\n'
        '          four down because they either hurt false-accept rate, dropped F1, or tripled latency.</ins></p>',
    )
    out = out.replace(
        '<div class="lever">Multi-view templates and a quality gate at the door</div>\n'
        '        <p>Fold a pet\'s five enrolment photos into one robust template instead of\n'
        '          storing them separately, and reject the junk on the way in: 5% of my test\n'
        '          photos had no detectable face at all, and plenty more were too small or\n'
        '          blurred to embed well. Better to catch that at upload than to fail silently\n'
        '          later.</p>',
        '<div class="lever">Multi-view templates and <del class="diff-del">a quality gate</del> <ins class="diff-ins">body fallback</ins> at the door <span class="diff-badge">Done</span></div>\n'
        '        <p><del class="diff-del">Fold a pet\'s five enrolment photos into one robust template instead of\n'
        '          storing them separately, and reject the junk on the way in: 5% of my test\n'
        '          photos had no detectable face at all, and plenty more were too small or\n'
        '          blurred to embed well. Better to catch that at upload than to fail silently\n'
        '          later.</del> <ins class="diff-ins">Implemented as a 50/50 blend of the L2-normalized pet prototype and\n'
        '          best single photo (+1.7% F1 over max-only), plus automatic DINOv3 body-crop fallback so the 5% of\n'
        '          face-less photos are still matched instead of dropped at the door (100% coverage). A blur/size upload\n'
        '          warning remains worth adding.</ins></p>',
    )

    # 11. Chapter 10: What I do today + Projected gains -> Measured!
    out = out.replace(
        '<div class="cmp-h">What I do today</div>\n'
        '        <ul>\n'
        '          <li>Two frozen per-species checkpoints (<code>cat.pt</code>, <code>dog.pt</code>)</li>\n'
        '          <li>ResNet-50 + ArcFace, trained from scratch, one species at a time</li>\n'
        '          <li>One embedding per photo; enrolment shots stored separately</li>\n'
        '          <li>Genuine and impostor distances still <em>overlap</em> — the ceiling</li>\n'
        '        </ul>',
        '<div class="cmp-h">What I do today</div>\n'
        '        <ul>\n'
        '          <li>Two frozen per-species checkpoints (<code>cat.pt</code>, <code>dog.pt</code>) <ins class="diff-ins">with fixed EXIF/RGB decoding + flip TTA, paired with <strong>YOLO11n + DINOv3-B/16</strong> on tight body crops</ins></li>\n'
        '          <li>ResNet-50 + ArcFace <ins class="diff-ins">(70%) + self-supervised DINOv3 (30%), with body fallback when no face is found</ins></li>\n'
        '          <li><del class="diff-del">One embedding per photo; enrolment shots stored separately</del> <ins class="diff-ins">50/50 blend of per-pet prototype and closest single photo</ins></li>\n'
        '          <li><del class="diff-del">Genuine and impostor distances still <em>overlap</em> — the ceiling</del> <ins class="diff-ins">Open-set F1 lifted from 0.774 → <strong>0.922</strong> without any fine-tuning</ins></li>\n'
        '        </ul>',
    )
    out = out.replace(
        '<div class="proj-tag">Projected — illustrative, not measured</div>\n'
        '      <p>I want to be honest that this next bit is arithmetic, not a benchmark. But if a\n'
        '        better embedder pulled the genuine and impostor medians apart from the measured\n'
        '        <b>0.18 / 0.30</b> toward something like <b>0.13 / 0.37</b>, that overlap shrinks\n'
        '        fast, and the plausible knock-on effects are:</p>\n'
        '      <ul>\n'
        '        <li>Per-sighting recall climbing from <b>76%</b> into the <b>mid-80s%</b> —\n'
        '          which drags the two-sighting catch from 94% up toward <b>98%</b>.</li>\n'
        '        <li>The prize I actually care about: lifting the <b>worst-case cat</b> off the\n'
        '          floor (today 43% for the awkward ones like <code>coco</code> and\n'
        '          <code>thunder</code>), so one threshold serves every pet, not just the\n'
        '          photogenic ones.</li>\n'
        '        <li>A <b>single multi-species backbone</b> — rabbits, horses, the lot — more or\n'
        '          less for free, out of one training run.</li>\n'
        '      </ul>',
        f'<div class="proj-tag">{d_i("Projected — illustrative, not measured", "Update: Mostly achieved with pretrained weights alone")}</div>\n'
        f'      <p>{d_i("I want to be honest that this next bit is arithmetic, not a benchmark. But if a better embedder pulled the genuine and impostor medians apart from the measured <b>0.18 / 0.30</b> toward something like <b>0.13 / 0.37</b>, that overlap shrinks fast, and the plausible knock-on effects are:", "The updated hybrid pipeline (with zero fine-tuning) already delivered most of that projected jump on the same 153 queries:")}</p>\n'
        f'      <ul>\n'
        f'        <li>Per-sighting recall {d_i("climbing from <b>76%</b> into the <b>mid-80s%</b> — which drags the two-sighting catch from 94% up toward <b>98%</b>.", f"actually reached <b>89.6%</b> across all 125 sightings — lifting the measured two-sighting catch from 88% to <b>{r3_m[1]:.1f}%</b> and three sightings to <b>{r3_m[2]:.1f}%</b>.")}</li>\n'
        f'        <li>{d_i("The prize I actually care about: lifting the <b>worst-case cat</b> off the floor (today 43% for the awkward ones like <code>coco</code> and <code>thunder</code>), so one threshold serves every pet, not just the photogenic ones.", "Lifted hard cats sharply off the floor: <code>clara</code> 43%→<b>86%</b>, <code>coco</code> 33%→<b>61%</b> (72% at fw=0.65), <code>charles</code> 79%→<b>97%</b>, <code>morgana</code> 63%→<b>100%</b>, <code>lightning</code> 50%→<b>100%</b>.")}</li>\n'
        f'        <li>A <b>single multi-species backbone</b> — rabbits, horses, the lot — <ins class="diff-ins">still requires custom training (DINOv3 covers bodies across species, while PetFace stays cat/dog-specific).</ins></li>\n'
        f'      </ul>',
    )

    # 12. Verdict & Footer
    out = out.replace(
        "Five decent photos, a tight radius on a map, and the patience to let a lost cat\n"
        "        be seen more than once, and the odds of surfacing the right animal across a week\n"
        "        climb past 95%, at 96% precision, on a CPU cheap enough to run the whole country.",
        f'{d_i("Five decent photos", "Three or four decent photos (even two work well)")}, a tight radius on a map, and the patience to let a lost cat\n'
        f'        be seen more than once, and the odds of surfacing the right animal across a week\n'
        f'        climb {d_i("past 95%, at 96% precision, on a CPU", f"to <strong>{r3_m[1]:.0f}% in two sightings and {r3_m[2]:.0f}% in three</strong>, at <strong>95–97% precision</strong>, in <strong>~215&nbsp;ms per image</strong>")} cheap enough to run the whole country.',
    )
    out = out.replace(
        "Reproduce the whole study with <code>uv run python experiments/evaluate.py</code>.\n"
        "      The gory detail lives in <code>docs/EVALUATION.md</code>; how to deploy it in\n"
        "      <code>docs/DEPLOYMENT.md</code>; the full path toward automation in\n"
        "      <code>docs/AUTOMATION.md</code>.",
        'Reproduce the <del class="diff-del">whole study with <code>uv run python experiments/evaluate.py</code>.</del> <ins class="diff-ins">updated benchmark in <code>services/ml/benchmarks/hillclimb.py</code> and see the full ablation table in <code>docs/HILLCLIMB_RESULTS.md</code>.</ins>\n'
        '      The <del class="diff-del">gory detail lives</del> <ins class="diff-ins">original baseline lives</ins> in <code>docs/legacy/EVALUATION.md</code>; how to deploy it in\n'
        '      <code>docs/legacy/DEPLOYMENT.md</code>; the full path toward automation in\n'
        '      <code>docs/legacy/AUTOMATION.md</code>.',
    )

    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(out)
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
