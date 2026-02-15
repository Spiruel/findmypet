# Directory Resolution: `FindMyPet` vs `findmypet-monorepo`

## Which Directory Is Canonical?

**`/Users/sambancroft/Documents/findmypet-monorepo` is the up-to-date, canonical codebase.**

| Aspect | `/Users/sambancroft/Documents/FindMyPet` (legacy) | `/Users/sambancroft/Documents/findmypet-monorepo` (canonical) |
| --- | --- | --- |
| Architecture | Single-repo prototype (`app/` Streamlit + `api/` FastAPI + `findmypet/` + ChromaDB + `web/` React) | 3-tier BFF monorepo (`apps/web` + `apps/bff` SQLite/R2 + `packages/shared` + `services/ml` FastAPI) |
| Image decoding & channels | Legacy `AnyFace`/`PetFace` BGR↔RGB mismatch and ignored EXIF orientation | Fixed EXIF-transposed RGB decoding (`image_utils.py`) and consistent RGB pipeline |
| ML backends | Frozen PetFace `r50` only | Pluggable `petface`, `dinov3`, `megadescriptor`, `hybrid`, flip TTA, prototype averaging |
| Frontend & BFF | Direct client calls to Python API, legacy `api/main.py` | React SPA -> Hono BFF (`apps/bff`) -> Python ML (`services/ml`), unit tested |
| Data & Weights | Held local photos (`Photos-001/`, `unseen/`, `tmp/`, `aligned_images/`), ChromaDB, `cat.pt`, `dog.pt`, `docs/`, `scrapers/` | Now reconciled with weights, docs, scrapers, and organized dataset under `data/` |

## What Was Migrated Here

All valuable assets from `/Users/sambancroft/Documents/FindMyPet` have been copied into `findmypet-monorepo`:

1. **Pretrained PetFace Weights** (gitignored):
   - `services/ml/vendor/PetFace/pretrained/cat.pt` (316 MB)
   - `services/ml/vendor/PetFace/pretrained/dog.pt` (185 MB)
   - `services/ml/vendor/AnyFace/yolov5_face/weights/yolov5l6_best.pt` was already present and verified identical by MD5 (`5ab72203143502d33f43eb5f337b2583`).
2. **Documentation & Baseline Evaluation Assets**:
   - `LICENSE.md`
   - `docs/legacy/{EVALUATION.md,AUTOMATION.md,DEPLOYMENT.md,blog/uk-deployment.md,assets/*}`
3. **Scrapers**:
   - `tools/scrapers/` (UK lost-and-found collectors from `FindMyPet/scrapers/`)
4. **Local Photo Dataset & Legacy Eval Cache** (gitignored under `data/`):
   - `data/datasets/uk_pets_v1/` (organized from `Photos-001/`, `unseen/`, and `tmp/` with SHA-256 deduplication and `manifest.json`)
   - `data/legacy_baseline/` (`eval_data.npz`, `eval_meta.json`, `eval_summary.json`)

## Status of Legacy Directory

`/Users/sambancroft/Documents/FindMyPet` has been left **untouched** as a safe local backup. Note that on macOS APFS (case-insensitive), `FindMyPet` and `findmypet` refer to the same directory. You can archive or delete it once you have verified everything in `findmypet-monorepo`.
