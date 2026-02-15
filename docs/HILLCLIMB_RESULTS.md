# FindMyPet Hillclimb Results

Empirical benchmark on the organized local dataset (`data/datasets/uk_pets_v1/`) comparing all candidate improvements against the **Streamlit / Legacy Baseline** (`docs/legacy/EVALUATION.md`, `docs/legacy/assets/eval_summary.json`).

Machine-readable results: [`docs/assets/hillclimb_summary.json`](assets/hillclimb_summary.json).

---

## 1. Benchmark Dataset & Protocol (`legacy_153`)

- **Enrolled Gallery:** 52 photos across 12 named cats (`charles`, `clara`, `coco`, `crystal`, `ginge`, `lightning`, `lola`, `mabel`, `max`, `mia`, `morgana`, `thunder`).
- **Held-Out Queries (153 total):** 125 genuine sightings across 11 enrolled cats + 28 impostors (`callie` × 5 + `unknown` × 23). Zero exact image duplicates between gallery and queries.
- **End-to-End (E2E) Scoring:** All 153 queries are evaluated (undetected queries count as misses on genuine pets, rather than being dropped from the denominator as in the legacy detected-only summary).
- **Sanity Splits:** Re-evaluated on `clean_dedup` (151 queries, removing 2 exact duplicate photos in `unseen/morgana`) and `callie_enrolled` (13 enrolled cats including `callie`, 23 `unknown` impostors).

---

## 2. Headline Comparison: Streamlit Baseline vs. Final Kept Stack

| Metric | R0: Streamlit / Legacy Baseline | R1: Fixed RGB+EXIF PetFace (`blend_50`) | R3 Kept Winner: `PetFace` + `DINOv3` (`YOLO11n` body crop, `fw=0.70`) | Delta vs. R0 |
| --- | ---: | ---: | ---: | ---: |
| **Query Coverage (`detected / 153`)** | 145 / 153 (94.8%) | 146 / 153 (95.4%) | **153 / 153 (100.0%)** | +5.2 pts |
| **Closed-Set Rank-1 Accuracy (`125` genuine)** | 0.760 | 0.888 | **0.944** | **+0.184** |
| **Open-Set Best F1 (E2E, 153 queries)** | 0.774 *(0.752 @0.27)* | 0.898 | **0.922** | **+0.148** |
| **Open-Set ROC-AUC (E2E)** | 0.902 | 0.954 | **0.959** | **+0.057** |
| **Recall @ Impostor FAR ≤ 5%** | 0.648 | 0.768 | **0.808** | **+0.160** |
| **Recall @ Precision ≥ 90%** | 0.624 | 0.880 | **0.936** | **+0.312** |
| **Region-Gated Best F1 (`geoF1`)** | 0.867 (P=0.871) | 0.926 (P=0.950) | **0.926 (P=0.957)** | **+0.059** |
| **Median Latency / Image** | ~1100 ms (CPU) | 167 ms | **213 ms** (CPU YOLOv5/11 + MPS embed) | **5.2x faster** |

*(Note: At the legacy Streamlit threshold `0.27` cosine distance = `0.73` similarity, R0 detected-only precision/recall/F1 was `0.842 / 0.714 / 0.773` with `7.7%` impostor FAR; fixing EXIF+RGB in R1 alone improved `@0.27` E2E F1 from `0.752` (`P=0.84, R=0.68`) to `0.836` (`P=0.97, R=0.74`) on `max_proto_or_img`.)*

---

## 3. Full Hillclimb Leaderboard (`legacy_153`)

| Rung | Description | Det | Rank-1 | E2E F1 | E2E AUC | R@FAR5 | R@P90 | Gen-Imp Gap | Geo F1 | Latency | Status |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `R0_legacy_streamlit_baseline` | Legacy ChromaDB + BGR↔RGB bug | 145/153 | 0.760 | 0.774 | 0.902 | 0.648 | 0.624 | 0.322 | 0.867 | 1100 ms | Baseline |
| `R1_noTTA_max_img` | Monorepo RGB+EXIF fix, PetFace r50, no TTA | 146/153 | 0.872 | 0.879 | 0.964 | 0.816 | 0.840 | 0.425 | 0.921 | 161 ms | Intermediate |
| `R1_flipTTA_max_img` | + Horizontal flip TTA | 146/153 | 0.872 | 0.881 | 0.963 | 0.800 | 0.856 | 0.416 | 0.925 | 167 ms | Kept (face TTA) |
| `R1_flipTTA_max_proto_or_img` | Old BFF rule: `max(proto, max_img)` | 146/153 | 0.872 | 0.881 | 0.958 | 0.784 | 0.856 | 0.436 | 0.925 | 167 ms | Replaced |
| `R1_flipTTA_blend_50` | **50/50 blend `0.5*proto + 0.5*max_img`** | 146/153 | 0.888 | 0.898 | 0.954 | 0.768 | 0.880 | 0.436 | 0.926 | 167 ms | **KEPT** |
| `R1d_detTuned_flipTTA_blend_50` | YOLOv5 `conf=0.15` + 1280px fallback | 150/153 | 0.896 | 0.897 | 0.950 | 0.768 | 0.888 | 0.432 | 0.927 | 167 ms | Torn down |
| `R1d_petface_bodyFallback_flipTTA` | Feed unaligned full image to PetFace | 153/153 | 0.872 | 0.875 | 0.952 | 0.784 | 0.840 | 0.419 | 0.917 | 172 ms | Torn down |
| `R2_megadescriptor_full_tta1` | MegaDescriptor-L-384, full image | 153/153 | 0.496 | 0.529 | 0.856 | 0.192 | 0.288 | 0.078 | 0.683 | 220 ms | Superseded |
| `R2_megadescriptor_yolo11_body_tta1` | MegaDescriptor-L-384, YOLO11n crop | 153/153 | 0.584 | 0.548 | 0.794 | 0.328 | 0.328 | 0.104 | 0.683 | 180 ms | Superseded |
| `R2_dinov3_full_tta0` | DINOv3-B/16, full uncropped image | 153/153 | 0.824 | 0.790 | 0.861 | 0.200 | 0.680 | 0.217 | 0.829 | 30 ms | Superseded |
| `R2_dinov3_yolo11_body_tta0` | **DINOv3-B/16, YOLO11n tight body crop** | 153/153 | 0.896 | 0.837 | 0.854 | 0.312 | 0.720 | 0.223 | 0.869 | 47 ms | **KEPT** |
| `R2_dinov3_yolo11_body_tta1` | DINOv3-B/16, YOLO11n crop + flip TTA | 153/153 | 0.896 | 0.834 | 0.858 | 0.344 | 0.768 | 0.232 | 0.856 | 75 ms | Torn down (slower) |
| `R3_hybrid_petface_mega_fw0.70` | Old monorepo hybrid (`PetFace + MegaDescriptor`) | 153/153 | 0.896 | 0.877 | 0.922 | 0.776 | 0.832 | 0.342 | 0.916 | 347 ms | Replaced |
| `R3_hybrid_3way_pf_dino_mega` | 3-way `PetFace + DINOv3 + MegaDescriptor` | 153/153 | 0.936 | 0.917 | 0.948 | 0.784 | 0.920 | 0.340 | 0.929 | 393 ms | Torn down |
| `R3_hybrid_detTuned_dino_fw0.70` | `conf=0.15` + 1280px + DINOv3 | 153/153 | 0.936 | 0.917 | 0.959 | 0.792 | 0.920 | 0.354 | 0.921 | 214 ms | Torn down |
| `R3_hybrid_fw0.65_fb` | `PetFace + DINOv3(y11)` `faceWeight=0.65` | 153/153 | 0.944 | 0.918 | 0.956 | 0.808 | 0.936 | 0.351 | 0.922 | 213 ms | Runner-up |
| **`R3_hybrid_fw0.70_fb`** | **`PetFace + DINOv3(y11)` `faceWeight=0.70` + fallback** | **153/153** | **0.944** | **0.922** | **0.959** | **0.808** | **0.936** | **0.354** | **0.926** | **213 ms** | **WINNER (KEPT)** |
| `R3_hybrid_fw0.70_confAware` | Downweight `faceWeight` on small/low-conf faces | 153/153 | 0.936 | 0.911 | 0.949 | 0.800 | 0.896 | 0.355 | 0.918 | 213 ms | Torn down |
| `R4_asnorm_all` | Gallery-cohort Adaptive S-Norm | 153/153 | 0.944 | 0.868 | 0.813 | 0.472 | 0.736 | 0.939 | 0.885 | 213 ms | Torn down |
| `R5_lightglue_yolo11_body_a0.20` | Stage 2 `DISK + LightGlue` Top-5 rerank | 153/153 | 0.944 | 0.929 | 0.959 | 0.776 | 0.944 | 0.305 | 0.932 | 614 ms | Torn down |
| `R6_dinov3_dense_mnn_a0.10` | Stage 2 DINOv3 foreground-masked patch MNN | 153/153 | 0.944 | 0.922 | 0.958 | 0.808 | 0.944 | 0.328 | 0.926 | 229 ms | Torn down |

### Leave-One-Identity-Out (LOIO) Stability for `faceWeight`
Holding out each of the 12 enrolled identities in turn confirmed `faceWeight = 0.70` is optimal on **10 / 12** folds (with `0.65` on `coco` and `0.75` on `charles`).

---

## 4. Sanity Split Verification (`clean_dedup` & `callie_enrolled`)

| Run | `legacy_153` (R@1 / F1 / AUC / FAR5) | `clean_dedup` (151q) | `callie_enrolled` (13 cats) |
| --- | --- | --- | --- |
| `R1_pf_flipTTA_max_proto_or_img` | 0.872 / 0.881 / 0.958 / 0.784 | 0.870 / 0.879 / 0.958 / 0.780 | 0.869 / 0.877 / 0.949 / 0.777 |
| `R1_pf_flipTTA_blend_50` | 0.888 / 0.898 / 0.954 / 0.768 | 0.886 / 0.896 / 0.954 / 0.764 | 0.885 / 0.892 / 0.944 / 0.762 |
| `R3_hybrid_pf_mega_fw0.70` | 0.896 / 0.877 / 0.922 / 0.776 | 0.894 / 0.874 / 0.922 / 0.772 | 0.885 / 0.871 / 0.920 / 0.762 |
| **`R3_hybrid_pf_dino_fw0.70`** | **0.944 / 0.922 / 0.959 / 0.808** | **0.943 / 0.921 / 0.959 / 0.805** | **0.938 / 0.921 / 0.954 / 0.800** |
| `R5_lightglue_y11_a0.20` | 0.944 / 0.929 / 0.959 / 0.776 | 0.943 / 0.927 / 0.959 / 0.772 | 0.938 / 0.927 / 0.953 / 0.769 |
| `R6_dinov3_mnn_a0.10` | 0.944 / 0.922 / 0.958 / 0.808 | 0.943 / 0.921 / 0.958 / 0.805 | 0.938 / 0.924 / 0.953 / 0.800 |

---

## 5. Per-Identity Recall Improvement (Baseline @0.27 vs. R3 Winner @Best)

| Pet | R0 (`@0.27`) | R3 Winner (`fw=0.70`) |
| --- | --- | --- |
| `charles` | 26 / 33 (79%) | **32 / 33 (97%)** |
| `clara` | 3 / 7 (43%) | **6 / 7 (86%)** |
| `coco` | 6 / 18 (33%) | **11 / 18 (61%)** |
| `crystal` | 5 / 5 (100%) | **5 / 5 (100%)** |
| `ginge` | 25 / 29 (86%) | **29 / 29 (100%)** |
| `lightning` | 2 / 4 (50%) | **4 / 4 (100%)** |
| `lola` | 4 / 7 (57%) | **6 / 7 (86%)** |
| `mabel` | 5 / 6 (83%) | **6 / 6 (100%)** |
| `mia` | 1 / 1 (100%) | **1 / 1 (100%)** |
| `morgana` | 5 / 8 (63%) | **8 / 8 (100%)** |
| `thunder` | 3 / 7 (43%) | **4 / 7 (57%)** |

---

## 6. Kept vs. Torn Down Decisions

| Component | Decision | Empirical Reason |
| --- | --- | --- |
| **Monorepo RGB + EXIF orientation fix** | **KEPT** | Eliminated double BGR↔RGB bug; single biggest jump (`F1 0.774 -> 0.879`, `R@P90 0.624 -> 0.840`). |
| **PetFace horizontal flip TTA (`enable_flip_tta=True`)** | **KEPT** | Did not hurt asymmetrical cats (`charles` 29/33 -> 30/33, `clara/mabel/morgana` unchanged); improved F1 (`0.893 -> 0.898` with `blend_50`). |
| **50/50 `proto` + `max_img` blending (`combinePrototypeAndBestImage`)** | **KEPT** | Outperformed `max(proto, max_img)` (`F1 0.881 -> 0.898`, `R@1 0.872 -> 0.888`, `R@P90 0.856 -> 0.880`). |
| **`YOLO11n` tight pet body cropper (`PetBodyCropper`)** | **KEPT** | Removing background lifted DINOv3 Rank-1 (`0.824 -> 0.896`), F1 (`0.790 -> 0.837`), and R@FAR5 (`0.200 -> 0.312`) at ~26 ms/image. |
| **Default `HYBRID_BODY_BACKEND=dinov3` (`DINOv3-B/16`, `enable_body_flip_tta=False`)** | **KEPT** | Beat `MegaDescriptor-L-384` hybrid by `+4.5%` F1 (`0.877 -> 0.922`), `+10.4%` R@P90, and `134 ms` faster; `tta=False` beat `tta=True` on DINOv3 (`0.837` vs `0.834`, 28 ms faster). |
| **Calibrated `faceWeight = 0.70` (`fuseSimilarity`)** | **KEPT** | Validated on 10/12 LOIO folds; lifted hybrid F1 to `0.922` (`R@1=0.944`, `R@P90=0.936`). |
| **`MegaDescriptor-L-384` as default body channel & 3-way fusion** | **TORN DOWN** | Scored `0.548` standalone F1 and `0.877` hybrid F1 (worse than PetFace alone); 3-way fusion (`0.917`) trailed PetFace+DINOv3 (`0.922`) and nearly doubled latency (`393 ms`). Retained only as optional backend. |
| **Lower YOLOv5 face threshold (`conf=0.15` + 1280px) & `confAware` weighting** | **TORN DOWN** | Both lowered hybrid F1 (`0.922 -> 0.917` / `0.911`) and Rank-1 (`0.944 -> 0.936`). |
| **Gallery-cohort Adaptive S-Norm (`R4`)** | **TORN DOWN** | Severely degraded open-set AUC (`0.959 -> 0.707–0.813`) and R@FAR5 (`0.808 -> 0.272–0.472`) due to tiny 11-pet gallery cohort size. |
| **Stage 2 `DISK + LightGlue` reranker (`R5`)** | **TORN DOWN** | Consistently lowered `R@FAR5` across all 3 splits (`0.808 -> 0.776`, `0.805 -> 0.772`, `0.800 -> 0.769`), narrowed gen-imp gap, tripled latency (`213 ms -> 614 ms`), and required `kornia` (uninstalled). |
| **Stage 2 `DINOv3` foreground-masked patch MNN (`R6`)** | **TORN DOWN** | Added complexity for zero F1/Rank-1/R@FAR5 improvement on `legacy_153` and `clean_dedup` while slightly lowering AUC (`0.959 -> 0.958`) and shrinking gen-imp gap (`0.354 -> 0.328`). |
| **`conservationxlabs/miewid-msv3`** | **TORN DOWN** | Incompatible with `transformers==5.24.1` (`MiewIdNet` missing `all_tied_weights_keys`). |
