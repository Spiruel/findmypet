#!/usr/bin/env python3
"""Generate a concise, realistic editorial blog post at docs/blog/uk-deployment-concise.html."""

from __future__ import annotations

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

from benchmarks.generate_blog_diff import compute_all_data, fig_to_data_uri

OUT_HTML = MONOREPO_ROOT / "docs" / "blog" / "uk-deployment-concise.html"


def make_concise_charts(d: dict) -> tuple[str, str]:
    # Chart 1: Before vs After genuine/impostor separation
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.0), sharey=True)
    bins = np.linspace(0, 1.0, 34)

    ax1.hist(d["r0_gen_dist"], bins, alpha=0.65, color="#2a9d8f", label=f"Genuine (med {np.median(d['r0_gen_dist']):.2f})")
    ax1.hist(d["r0_imp_dist"], bins, alpha=0.65, color="#e76f51", label=f"Impostor (med {np.median(d['r0_imp_dist']):.2f})")
    ax1.axvline(0.27, color="#211d18", ls="--", lw=1.4, label="Old cutoff 0.27")
    ax1.set_title("Original Baseline (R0): PetFace + BGR bug", fontsize=10.5, fontweight="bold")
    ax1.set_xlabel("Cosine distance (1 − similarity)")
    ax1.set_ylabel("Count")
    ax1.legend(fontsize=8.5)
    ax1.grid(alpha=0.25)

    ax2.hist(d["r3_gen_dist"], bins, alpha=0.65, color="#2a9d8f", label=f"Genuine (med {np.median(d['r3_gen_dist']):.2f})")
    ax2.hist(d["r3_imp_all_dist"], bins, alpha=0.65, color="#e76f51", label=f"Impostor (med {np.median(d['r3_imp_all_dist']):.2f})")
    ax2.axvline(0.481, color="#1b7a4a", ls="--", lw=1.4, label="Triage cutoff 0.48 (sim 0.52)")
    ax2.axvline(0.336, color="#211d18", ls=":", lw=1.4, label="Strict alert 0.34 (sim 0.66)")
    ax2.set_title("Updated Stack (R3): Fixed PetFace + DINOv3 (YOLO11n)", fontsize=10.5, fontweight="bold")
    ax2.set_xlabel("Hybrid distance (1 − fused score)")
    ax2.legend(fontsize=8.5)
    ax2.grid(alpha=0.25)

    fig.tight_layout()
    chart_dist = fig_to_data_uri(fig)

    # Chart 2: Threshold sweep (FPR vs TPR / Precision / F1)
    fig, ax = plt.subplots(figsize=(8.6, 4.2))
    ths_d = d["ths_d"]
    ax.plot(ths_d, d["F1"], color="#1b7a4a", lw=2.3, label="R3 Open-Set F1 (peak 0.922)")
    ax.plot(ths_d, d["P"], "--", color="#2a7f74", lw=1.8, label="R3 Precision")
    ax.plot(ths_d, d["R"], ":", color="#264653", lw=2.0, label="R3 Recall / TPR (all 125)")
    ax.plot(ths_d, d["FAR"], "-.", color="#e76f51", lw=1.8, label="R3 Impostor FPR (28 strangers)")
    ax.axvline(0.481, color="#1b7a4a", ls="--", alpha=0.65, label="Triage (0.48 / sim 0.52)")
    ax.axvline(0.336, color="#211d18", ls=":", alpha=0.75, label="Strict alert (0.34 / sim 0.66)")
    ax.axhline(0.774, color="#c9583a", ls=":", alpha=0.75, label="R0 Baseline F1 (0.774)")
    ax.set_xlabel("Hybrid distance threshold (1 − fused similarity)")
    ax.set_ylabel("Rate / Score")
    ax.set_title("Operating-point trade-off: Triage vs. Strict Alerts")
    ax.set_ylim(0, 1.04)
    ax.grid(alpha=0.25)
    ax.legend(loc="lower left", fontsize=8.3, ncol=2)
    fig.tight_layout()
    chart_sweep = fig_to_data_uri(fig)

    return chart_dist, chart_sweep


def build_html(chart_dist: str, chart_sweep: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Finding lost cats from photos — honestly</title>
<style>
  :root{{
    --paper:#f5f2ea; --paper-raised:#fbf9f3; --ink:#211d18; --ink-soft:#5c554a;
    --rule:#ddd5c6; --amber:#b06f16; --amber-soft:#c99653;
    --teal:#2a7f74; --coral:#c9583a;
    --measure:66ch;
    --serif:"Iowan Old Style","Palatino Linotype",Palatino,"Book Antiqua",Georgia,"Times New Roman",serif;
    --sans:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
    --mono:ui-monospace,"SF Mono","Cascadia Mono",Menlo,Consolas,monospace;
  }}
  @media (prefers-color-scheme:dark){{
    :root{{
      --paper:#181511; --paper-raised:#211d18; --ink:#ece5d7; --ink-soft:#a89e8c;
      --rule:#332d24; --amber:#e0a24f; --amber-soft:#b98a48;
      --teal:#5bb3a4; --coral:#e6795a;
    }}
  }}
  *{{box-sizing:border-box}}
  body{{margin:0;background:var(--paper);color:var(--ink);
    font-family:var(--serif);font-size:19px;line-height:1.62;
    -webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility;}}
  .wrap{{max-width:var(--measure);margin:0 auto;padding:0 24px}}
  .eyebrow{{font-family:var(--sans);text-transform:uppercase;letter-spacing:.18em;
    font-size:12px;font-weight:600;color:var(--amber)}}
  a{{color:var(--amber);text-underline-offset:3px;text-decoration-thickness:1px}}

  header.hero{{padding:72px 0 24px}}
  .hero .eyebrow{{margin-bottom:18px}}
  h1{{font-size:clamp(36px,6vw,56px);line-height:1.06;letter-spacing:-.015em;
    font-weight:700;margin:0 0 18px;text-wrap:balance}}
  .dek{{font-size:clamp(19px,2.4vw,23px);line-height:1.45;color:var(--ink-soft);
    font-style:italic;margin:0 0 24px;max-width:58ch}}
  .meta{{font-family:var(--sans);font-size:13px;color:var(--ink-soft);
    display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;
    padding-top:16px;border-top:1px solid var(--rule)}}
  .meta b{{color:var(--ink);font-weight:600}}
  .meta .dot{{width:4px;height:4px;border-radius:50%;background:var(--amber-soft)}}

  article{{padding:12px 0 40px}}
  article p{{margin:0 0 20px}}
  .lead::first-letter{{font-size:3.2em;line-height:.82;float:left;padding:.06em .10em 0 0;
    color:var(--amber);font-weight:700}}
  h2{{font-size:clamp(24px,3.2vw,30px);line-height:1.15;letter-spacing:-.01em;
    margin:44px 0 10px;text-wrap:balance}}
  h2 .num{{font-family:var(--sans);font-size:12px;font-weight:700;color:var(--amber);
    letter-spacing:.12em;display:block;margin-bottom:8px}}
  ul{{margin:0 0 20px;padding-left:1.15em}}
  li{{margin:0 0 10px}}
  code{{font-family:var(--mono);font-size:.82em;background:var(--paper-raised);
    border:1px solid var(--rule);border-radius:4px;padding:.08em .4em}}

  .stats{{display:grid;grid-template-columns:repeat(4,1fr);gap:1px;
    background:var(--rule);border:1px solid var(--rule);border-radius:12px;overflow:hidden;
    margin:26px 0 8px}}
  .stat{{background:var(--paper-raised);padding:18px 14px;text-align:center}}
  .stat .n{{font-family:var(--sans);font-weight:700;font-size:28px;letter-spacing:-.02em;
    font-variant-numeric:tabular-nums;color:var(--ink);line-height:1.05}}
  .stat .n.amber{{color:var(--amber)}}
  .stat .l{{font-family:var(--sans);font-size:11px;text-transform:uppercase;
    letter-spacing:.08em;color:var(--ink-soft);margin-top:8px;line-height:1.3}}
  .band-note{{font-family:var(--sans);font-size:12px;color:var(--ink-soft);
    text-align:center;margin:0 0 6px}}

  figure{{margin:30px 0}}
  figure .frame{{background:#fff;border:1px solid var(--rule);border-radius:10px;
    padding:12px;box-shadow:0 1px 0 rgba(0,0,0,.03)}}
  figure img{{display:block;width:100%;height:auto;border-radius:4px}}
  figcaption{{font-family:var(--sans);font-size:13px;line-height:1.5;color:var(--ink-soft);
    margin-top:10px;padding-left:12px;border-left:2px solid var(--amber)}}
  figcaption b{{color:var(--ink);font-weight:600}}

  table.op-table{{width:100%;border-collapse:collapse;margin:24px 0;
    font-family:var(--sans);font-size:14px;background:var(--paper-raised);
    border:1px solid var(--rule);border-radius:10px;overflow:hidden}}
  table.op-table th,table.op-table td{{padding:11px 13px;text-align:left;border-bottom:1px solid var(--rule)}}
  table.op-table th{{font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--ink-soft);font-weight:700}}
  table.op-table tr:last-child td{{border-bottom:0}}
  table.op-table td.num,table.op-table th.num{{text-align:right;font-variant-numeric:tabular-nums}}

  .callout{{background:var(--paper-raised);border:1px solid var(--rule);
    border-left:3px solid var(--coral);border-radius:10px;padding:20px 22px;margin:28px 0}}
  .callout .eyebrow{{color:var(--coral);margin-bottom:10px}}
  .callout p,.callout li{{font-size:17px;line-height:1.55}}
  .callout ul{{margin:0}}

  .verdict{{border-top:2px solid var(--ink);margin-top:44px;padding-top:22px}}
  .verdict .eyebrow{{margin-bottom:12px}}
  .pill{{display:inline-block;font-family:var(--sans);font-size:12px;font-weight:600;
    letter-spacing:.03em;padding:4px 11px;border-radius:999px;
    background:color-mix(in srgb,var(--teal) 16%,transparent);color:var(--teal);
    border:1px solid color-mix(in srgb,var(--teal) 35%,transparent)}}

  footer{{border-top:1px solid var(--rule);margin-top:44px;padding:22px 0 60px;
    font-family:var(--sans);font-size:13px;color:var(--ink-soft)}}

  @media (max-width:560px){{
    body{{font-size:18px}}
    .stats{{grid-template-columns:repeat(2,1fr)}}
    header.hero{{padding:48px 0 18px}}
  }}
</style>
</head>
<body>
<div class="wrap">
  <header class="hero">
    <div class="eyebrow">Build Log · Realistic Assessment</div>
    <h1>Finding lost cats from photos — honestly</h1>
    <p class="dek">Microchips only work after someone catches the cat. Real reunions run on
      blurry sightings scattered across AnimalSearchUK and Facebook groups. Here is what we built,
      how well it actually separates look-alikes, and where the data still falls short.</p>
    <div class="meta">
      <span><b>FindMyPet</b></span>
      <span class="dot"></span>
      <span>153 held-out sightings · 12 enrolled cats · 28 strangers</span>
      <span class="dot"></span>
      <span>~4 min read</span>
    </div>
  </header>

  <article>
    <p class="lead">Compulsory cat microchipping is good policy and quietly useless in the moment
      that matters most: the neighbour who snaps a stray in their garden isn't carrying a scanner.
      In practice, reunions depend on thousands of lost-and-found photographs — on platforms like
      <a href="https://www.animalsearchuk.co.uk/">AnimalSearchUK</a> (~45,000 cases) and regional
      Facebook groups — matched by owners scrolling and squinting through pages of look-alikes.</p>

    <div class="band-note">Held-out performance across all 153 sightings (zero dropped at the door)</div>
    <div class="stats">
      <div class="stat"><div class="n amber">94.4%</div><div class="l">Top-1 match<br>(97.6% in Top-3)</div></div>
      <div class="stat"><div class="n">95–99%</div><div class="l">Precision<br>(mode-dependent)</div></div>
      <div class="stat"><div class="n">97%</div><div class="l">Caught within<br>2 sightings (99% in 3)</div></div>
      <div class="stat"><div class="n">~0.22s</div><div class="l">Per image<br>(CPU + MPS)</div></div>
    </div>

    <h2><span class="num">01 · THE CURRENT IMPLEMENTATION</span>Two pretrained eyes, plus a map</h2>
    <p>Instead of training a model from scratch, the current monorepo pipeline fuses two
      complementary pretrained channels behind a FastAPI ML service and a TypeScript/SQLite
      backend:</p>
    <ul>
      <li><strong>Face channel (70% weight):</strong> EXIF-aware RGB decoding, YOLOv5-face 5-point
        alignment, and frozen <strong>PetFace</strong> ArcFace ResNet-50 embeddings with
        horizontal-flip TTA. (Fixing a legacy BGR↔RGB swap and EXIF orientation bug alone raised
        open-set F1 from 0.774 to 0.879.)</li>
      <li><strong>Body &amp; coat channel (30% weight + fallback):</strong> A lightweight
        <strong>YOLO11n</strong> detector crops tightly around the cat to strip out sofas and lawns,
        then a frozen self-supervised <strong>DINOv3-B/16</strong> embeds coat markings and
        silhouette. When a photo is side-on or blurry and YOLOv5 finds no face (~5% of sightings),
        the body channel still scores it instead of dropping it at the door.</li>
      <li><strong>Matching &amp; filtering:</strong> Each enrolled pet is scored via a 50/50 blend
        of its average embedding ("prototype") and its closest single saved photo, filtered by an
        expanding-radius location gate and report recency.</li>
    </ul>
    <p>We also benchmarked heavier SOTA ideas on the same data — <code>MegaDescriptor-L-384</code>,
      <code>DISK+LightGlue</code> keypoint reranking, DINOv3 dense patch matching, and small-cohort
      <code>AS-Norm</code> — and stripped every one of them out because they either raised false
      positives, lowered F1, or tripled latency.</p>

    <h2><span class="num">02 · DOES IT ACTUALLY WORK?</span>Strong triage — not autopilot</h2>
    <p>On 153 held-out sightings (125 genuine across 11 cats + 28 impostor strangers), open-set
      F1 jumped from <strong>0.774 → 0.922</strong> (ROC-AUC <strong>0.902 → 0.959</strong>), and
      hard cats improved sharply (<code>clara</code> 43%→86%, <code>coco</code> 33%→61%,
      <code>charles</code> 79%→97%, <code>morgana</code> 63%→100%). Two enrolled owner photos
      (<strong>83.4%</strong>) now beat five in the original system (75.5%).</p>

    <figure>
      <div class="frame"><img alt="Genuine vs Impostor distance distributions before and after" src="{chart_dist}"></div>
      <figcaption><b>Before vs. after separation.</b> Fixing colour channels and fusing DINOv3 body
        crops pushes genuine matches (median distance 0.21) well clear of impostors (0.52 overall,
        0.57 pure strangers).</figcaption>
    </figure>

    <p>Crucially, one threshold does not fit every job. Showing a ranked shortlist to a searching
      owner can tolerate an occasional false lead; firing an automated email or push alert cannot:</p>

    <table class="op-table">
      <thead>
        <tr>
          <th>Operating Mode</th>
          <th class="num">Similarity Cutoff</th>
          <th class="num">Recall (TPR)</th>
          <th class="num">Precision</th>
          <th class="num">Impostor FPR (of 28)</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td><strong>Visual Triage / Search</strong> (Top-K shortlist)</td>
          <td class="num">&ge; 0.52</td>
          <td class="num">89.6%</td>
          <td class="num">94.9%</td>
          <td class="num">14.3% (4/28)</td>
        </tr>
        <tr>
          <td><strong>Balanced</strong></td>
          <td class="num">&ge; 0.58</td>
          <td class="num">86.4%</td>
          <td class="num">96.4%</td>
          <td class="num">7.1% (2/28)</td>
        </tr>
        <tr>
          <td><strong>Strict Alert</strong> (notifications)</td>
          <td class="num">&ge; 0.66</td>
          <td class="num">80.8%</td>
          <td class="num">99.0%</td>
          <td class="num">0.0% (0/28)</td>
        </tr>
      </tbody>
    </table>

    <figure>
      <div class="frame"><img alt="Open-set threshold sweep comparing Precision, Recall, F1 and Impostor FPR" src="{chart_sweep}"></div>
      <figcaption><b>Where to set the dial.</b> Even without geography, strict-alert mode catches
        ~81% of single sightings (and ~98% across 2–3 sightings) at 99% precision on this set —
        while triage mode reaches ~90% single-shot recall (97.6% in Top-3).</figcaption>
    </figure>

    <div class="callout">
      <div class="eyebrow">Realistic Caveats — Don't Overclaim This</div>
      <ul>
        <li><strong>Is it "just triage"? Yes — and on AnimalSearchUK, triage is huge.</strong>
          Turning 500–2,000 regional listings into a 10-second Top-5 visual check saves owners
          hours of desperate scrolling. An unattended auto-reuniter is neither safe nor needed.</li>
        <li><strong>Our dataset is too small for national confidence.</strong> 12 cats and 28
          strangers proves the upgrade works, <em>not</em> that real-world FPR is zero (0/28 still
          has a 95% confidence interval up to <strong>12.1%</strong>). Crucially, it does not yet
          stress-test 50 plain black shorthairs or 50 brown tabbies living in the same postcode.</li>
        <li><strong>Platform rollout is a data/GDPR problem as much as ML.</strong> Partnering with
          sites like AnimalSearchUK beats brittle scraping, and storing embeddings + coarse
          area/date avoids hoarding personal phone numbers or EXIF home coordinates.</li>
      </ul>
    </div>

    <h2><span class="num">03 · PUSHING IT TO TRUE SOTA</span>Three things worth doing next</h2>
    <ul>
      <li><strong>Scale validation &amp; cohort calibration:</strong> Evaluate against 500–2,000
        UK same-breed look-alikes before locking alert thresholds, and enable Adaptive S-Norm once
        a real 200+ pet cohort exists (it failed on our 11-cat cohort, which was too tiny).</li>
      <li><strong>Commercially licensed fine-tuning:</strong> PetFace weights are non-commercial
        research-only. Fine-tuning a unified DINOv3/metric backbone on licensed shelter/partner data
        with hard same-coat negatives removes the licensing blocker and widens coverage to all
        species.</li>
      <li><strong>Human-in-the-loop verification:</strong> Log every confirmed/rejected match on
        shortlists to continuously mine hard negatives — and only auto-confirm when high visual
        score, tight geography, and secondary signals (collar, microchip, or close-up nose-print)
        agree.</li>
    </ul>

    <div class="verdict">
      <div class="eyebrow">Bottom Line</div>
      <p><span class="pill">Ready to pilot as visual triage</span></p>
      <p>The current hybrid stack (<strong>PetFace + YOLO11n + DINOv3</strong>) is fast,
        self-contained, and genuinely strong enough to power "upload a photo → check these top 5
        nearby matches" on a platform like AnimalSearchUK — while reserving proactive email alerts
        for stricter thresholds and larger-scale calibration.</p>
    </div>

    <footer>
      Full benchmark &amp; ablation log: <code>docs/HILLCLIMB_RESULTS.md</code> · Reproduce with
      <code>services/ml/benchmarks/hillclimb.py</code>.
    </footer>
  </article>
</div>
</body>
</html>
"""


def main() -> None:
    data = compute_all_data()
    chart_dist, chart_sweep = make_concise_charts(data)
    html = build_html(chart_dist, chart_sweep)
    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html)
    print(f"Wrote {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
