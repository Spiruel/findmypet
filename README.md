# FindMyPet.ai Monorepo

AI-powered lost and found pet matching platform built as a 3-tier **Backend-for-Frontend (BFF)** monorepo.

## Architecture

```text
┌─────────────────────┐      /api/*      ┌───────────────────────────┐    HTTP/JSON    ┌──────────────────────────────┐
│  apps/web           │ ───────────────► │  apps/bff                 │ ──────────────► │  services/ml                 │
│  React + Vite + TS  │                  │  Hono + Node 24 SQLite    │                 │  FastAPI + PyTorch           │
│  (SPA, port 5173)   │ ◄─────────────── │  R2 / Local Disk Storage  │ ◄────────────── │  YOLOv5-face + PetFace /     │
└─────────────────────┘                  │  (port 3001)              │                 │  DINOv3 / MegaDescriptor     │
                                         └───────────────────────────┘                 └──────────────────────────────┘
```

### Workspaces & Services

- **`packages/shared` (`@findmypet/shared`)**: Shared Zod schemas, TypeScript DTOs, cosine similarity, prototype averaging, haversine distance, and hybrid face/body/geo fusion utilities.
- **`apps/bff` (`@findmypet/bff`)**: TypeScript Hono BFF owning request validation, SQLite persistence (`node:sqlite`), Cloudflare R2 / local JPEG storage, cross-matching lost ↔ found reports, and optional production SPA serving.
- **`apps/web` (`@findmypet/web`)**: React + Vite + Tailwind frontend communicating exclusively with `/api/*` on the BFF.
- **`services/ml`**: Stateless Python FastAPI inference microservice handling EXIF-aware RGB decoding, YOLOv5-face detection & in-memory 5-point similarity alignment, flip Test-Time Augmentation (TTA), multi-photo prototype averaging, and pluggable embedders (`petface`, `dinov3`, `megadescriptor`, `hybrid`).

---

## Local Development Quickstart

### 1. Install Node workspaces

```bash
npm install
npm run build
```

### 2. Set up the Python ML service

```bash
cd services/ml
uv venv --python 3.12
uv pip install -e ".[dev]"
# Optional SOTA backends (DINOv3 & MegaDescriptor):
# uv pip install -e ".[sota,dev]"

# Download PetFace cat.pt and dog.pt weights:
uv run python scripts/download_weights.py
cd ../..
```

### 3. Configure environment

```bash
cp .env.example .env
```

### 4. Run all services

In terminal 1 (ML service on port `8001`):

```bash
npm run dev:ml
```

In terminal 2 (BFF on port `3001` + Vite SPA on port `5173` with `/api` proxy):

```bash
npm run dev
```

Open `http://localhost:5173`.

---

## Pluggable ML Backends (`EMBEDDER_BACKEND`)

| Mode | Description | Dependencies / Notes |
| --- | --- | --- |
| `petface` (default) | PetFace ArcFace ResNet-50 trained on 257k+ animal individuals | Requires `cat.pt` & `dog.pt` (`scripts/download_weights.py`) |
| `dinov3` | Meta DINOv3 ViT self-supervised dense/global embeddings (`facebook/dinov3-vitb16-pretrain-lvd1689m`) | Install `.[dinov3]`; gated HF models require `HF_TOKEN` |
| `megadescriptor` | BVRA `MegaDescriptor-L-384` multi-species animal Re-ID Swin backbone | Install `.[megadescriptor]` |
| `hybrid` | Dual-channel: **PetFace** on aligned faces + **MegaDescriptor / DINOv3** on full-body/coat crops | Set `HYBRID_BODY_BACKEND=megadescriptor` or `dinov3` |

Note: Embeddings across different models live in different vector spaces. Re-embed or reset the SQLite database if you switch `EMBEDDER_BACKEND` in production.

---

## Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

The BFF serves both `/api/*` and the built React SPA at `http://localhost:3001`.
