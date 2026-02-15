# Deployment guide

**Live demo:** frontend https://findmypetai.netlify.app → API
https://findmypet-api-872333660938.europe-west2.run.app (Cloud Run, CPU). The API
scales to zero, so the first request after idle cold-starts (~10–20 s); the DB is
ephemeral (empty on cold start) — this is a pipeline demo, not a populated service.

FindMyPet has three deployable pieces:

1. **`api/`** — a FastAPI service that runs the model pipeline.
2. **`web/`** — a React/Vite single-page app that talks to the API.
3. **`app/`** — a self-contained Streamlit demo (no API; good for local testing).

Everything below assumes you are in the repo root and using
[uv](https://docs.astral.sh/uv/).

---

## 0. Prerequisites

- Python 3.10–3.12 (uv will fetch one if needed).
- Node 18+ (for the web frontend).
- The model weights (gitignored):
  - `PetFace/pretrained/cat.pt`, `PetFace/pretrained/dog.pt`
  - `weights/yolov5l6_best.pt`

```bash
uv sync --extra eval --extra app --extra api
bash scripts/download_weights.sh          # set DETECTOR_URL if you host the detector yourself
cp .env.example .env                       # then fill it in
```

> **Security:** the `.env.example` lists every secret the system reads from the
> environment. Never hardcode them. If you inherited old credentials from this
> repo's history, rotate them before deploying.

---

## Hosting: what runs where (and free options)

Three pieces, two very different hosting needs:

- **Frontend (`web/`)** — static files. Any CDN/static host. Trivial and free.
- **API (`api/`)** — a long-lived Python process holding ~2 GB of PyTorch + model
  weights and doing ~1 s/image CPU inference. It needs a **real container or VM**,
  not tight-limit serverless.
- **Streamlit demo (`app/`)** — UI *and* inference in one process → an all-in-one host.

### Will the API run on Netlify? No.

Netlify hosts the static frontend beautifully, but its serverless Functions cap at
tight memory and ~10–26 s and cannot hold a 300 MB model warm. **The inference API
cannot run on Netlify** — put it on a CPU host and point the frontend at it. (CPU
inference itself is fine — ~1.1 s/image measured — just not inside Netlify's sandbox.)

### Free CPU hosts for the API (verify current limits — tiers change)

| Host | Free tier (approx.) | Fit for this API |
|---|---|---|
| **Google Cloud Run** | scale-to-zero; generous monthly free (2M req, 360k GB-s); up to 4 GB+ | **Best free** — Docker, effectively £0 at low traffic; needs a GCP account with billing enabled; cold starts |
| **Oracle Cloud Always Free** | ARM Ampere VM, up to 4 cores / **24 GB**, free forever | Most powerful; run the whole stack; you manage the box + account |
| **Hugging Face Spaces** (Docker) | 2 vCPU, 16 GB — **but now needs HF PRO (~$9/mo)** | Was free; HF now gates Docker/Gradio Spaces behind PRO (only *static* Spaces are free). Great once you have PRO; bundle is ready in `deploy/hf-space/`. |
| **Streamlit Community Cloud** | ~1 GB RAM | Hosts the Streamlit `app/` (UI+inference in one); RAM is tight — load a single species model |
| Render / Fly.io free | 512 MB / 256 MB | Too little RAM for torch — OK for the frontend, **not** the API |

> **Heads-up (2026):** Hugging Face changed its policy — **Docker Spaces are no longer
> free**; `cpu-basic` for Docker/Gradio now requires a PRO subscription. Only *static*
> Spaces remain free. So the free-API crown has moved to **Cloud Run** (or an Oracle
> Always-Free VM). The Docker bundle in `deploy/hf-space/` is standard and runs on any
> of them.

### So: Netlify + a CPU host, or one all-in-one provider?

- **Best free API host now:** **Google Cloud Run** — same Docker image, scale-to-zero,
  £0 at demo traffic (needs a GCP billing account, but the free tier covers it). Or an
  **Oracle Always-Free VM** if you'd rather run a box you own.
- **Nicest combo (what this repo is wired for):** React on **Netlify** (already live) +
  the Docker API on **Cloud Run**. Fast CDN frontend, autoscaling inference.
- **If you have HF PRO:** the `deploy/hf-space/` bundle + `deploy/hf_deploy.py` deploy
  the API to a Space in one command.
- **Truly-free all-in-one, no card:** **Streamlit Community Cloud** running `app/`
  (keep memory lean — load one model).

### Deploy the API to Hugging Face Spaces (free, recommended)

1. Create a **Docker** Space (huggingface.co → New Space → SDK: Docker).
2. Add `api/`, `findmypet/`, `AnyFace/`, `PetFace/`, `findmypet_db/` and the
   `api/Dockerfile` (expose port **7860** — HF's expected port; change the `CMD`
   `--port` to 7860).
3. In the Space **Settings → Secrets**, set `API_TOKEN`, and the `R2_*` vars if you
   use image storage. Weights download at build time (see the Dockerfile).
4. The Space serves at `https://<user>-<space>.hf.space` — set that as the
   frontend's `VITE_API_BASE_URL` and add it to the API's CORS `origins`.

> ⚠️ **Frontend token is public.** `VITE_API_TOKEN` is inlined into the JS bundle by
> Vite — it is **not** a secret and never can be in a browser app. Do not reuse a
> sensitive value for it. Treat the API token as a light rate-gate only, and actually
> protect the API with a **CORS origin allowlist + rate limiting** (or a server-side
> proxy that holds the real secret — see `web/proxy-server.cjs`). The deployed demo
> uses a throwaway `public-demo-token`.

---

## 1. Local development

### API

```bash
export API_TOKEN=dev-token         # required; the API fails closed if unset
uv run --extra api uvicorn api.main:app --reload --port 8000
# http://127.0.0.1:8000/docs  for the interactive API
```

**Auth:** every endpoint except `/`, `/docs`, `/openapi.json` and `/redoc`
requires `Authorization: Bearer $API_TOKEN`. The frontend sends this automatically
from `VITE_API_TOKEN` — set the two to the same value. Generate a real token with
`python -c "import secrets; print(secrets.token_urlsafe(32))"`.

### Web frontend

```bash
cd web
npm install
echo "VITE_API_BASE_URL=http://127.0.0.1:8000" > .env
echo "VITE_API_TOKEN=dev-token" >> .env
npm run dev            # http://localhost:5173
```

### Streamlit demo (no API)

```bash
uv run --extra app streamlit run app/frontend_app.py
```

---

## 2. API on Google Cloud Run (the deployed setup)

The deploy bundle lives in `deploy/hf-space/` — a **portable Docker image** (code +
the three model weights baked in, so no download-at-build dependency). Rebuild it
any time with `bash deploy/build_hf_space.sh` (the copied code/weights are gitignored;
only the Dockerfile/requirements/README/.gcloudignore are tracked). The same image
runs on Cloud Run, an HF PRO Space, or any Docker host — the Dockerfile listens on
`${PORT:-7860}`, so Cloud Run's `$PORT=8080` and HF's 7860 both work.

```bash
# one-time project setup (uses your gcloud auth + a billing account)
PID="findmypet-api-$RANDOM"
gcloud projects create "$PID" --name="FindMyPet API"
gcloud billing projects link "$PID" --billing-account=<YOUR_BILLING_ID>
gcloud config set project "$PID"
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com

# build + deploy from the bundle (deploy/hf-space/.gcloudignore forces the full
# context to upload — without it, gcloud follows .gitignore and ships nothing)
bash deploy/build_hf_space.sh
gcloud run deploy findmypet-api \
  --source deploy/hf-space \
  --region europe-west2 \
  --memory 4Gi --cpu 2 --timeout 300 \
  --allow-unauthenticated \
  --set-env-vars "API_TOKEN=<token>,CHROMA_PATH=/tmp/chroma"
```

- `--allow-unauthenticated` makes the service reachable from a browser; the app's own
  bearer token + CORS allowlist are the gate (Cloud Run IAM can't be used by a browser).
- Local Docker run: `docker build -t findmypet-api deploy/hf-space && docker run -p 8080:8080 -e API_TOKEN=dev -e PORT=8080 findmypet-api`.

Sizing notes (measured — see `docs/EVALUATION.md`):
- Cold model load ≈ 1.3 s (detector) + 0.35 s (embedder), plus container cold start.
  With scale-to-zero (free tier) the first request after idle pays this; add
  `--min-instances 1` to keep it warm (leaves the free tier — small ongoing cost).
- Warm inference ≈ **1.1 s/image on 2 CPU cores** — no GPU. Request timeout 300 s is
  generous headroom over a cold start.
- Memory: 4 GiB comfortable; the two models + torch resident set is ~2 GiB.
- **ChromaDB on Cloud Run is ephemeral** (scale-to-zero wipes `/tmp`). Fine for a demo;
  for persistence use a managed vector store or Cloud Run + a mounted volume / external
  Chroma (see §4).

### Object storage (Cloudflare R2)

Aligned/cropped images are uploaded to R2 and served from its public endpoint.
Create a bucket, an API token scoped to it, and set `R2_*` in the environment.
`api/storage.py` and `api/main.py` both read exclusively from env vars.

---

## 3. Web frontend on Netlify

The frontend is **already deployed**: **https://findmypetai.netlify.app**
(it loads standalone; matching only works once an API is live at
`VITE_API_BASE_URL`).

**Option A — connect a Git repo (recommended for ongoing work).** Point Netlify at
the repo; `web/netlify.toml` already sets base `web`, build `npm install && npm run
build`, publish `dist`, and the SPA redirect. Set `VITE_API_BASE_URL` and
`VITE_API_TOKEN` in Netlify → Site settings → Environment. Every push redeploys.

**Option B — build locally and zip-deploy via the API** (what produced the live
site; token lives in `.env` as `NETLIFY_AUTH_TOKEN` / `NETLIFY_SITE_ID`):

```bash
cd web
# NB: VITE_* values are inlined into the PUBLIC bundle — never a real secret.
VITE_API_BASE_URL="https://<your-api-host>" VITE_API_TOKEN="public-demo-token" npm run build
printf '/*    /index.html   200\n' > dist/_redirects        # SPA fallback
( cd dist && zip -qr -X ../site.zip . )
source ../.env                                              # NETLIFY_AUTH_TOKEN, NETLIFY_SITE_ID
curl -X POST "https://api.netlify.com/api/v1/sites/$NETLIFY_SITE_ID/deploys" \
  -H "Authorization: Bearer $NETLIFY_AUTH_TOKEN" -H "Content-Type: application/zip" \
  --data-binary @site.zip
```

- Add the Netlify domain to the API's CORS `origins` list in `api/main.py` (the live
  domain is already listed).
- **Do not** put a sensitive token in `VITE_API_TOKEN` — see the boxed warning above.

---

## 4. Database (ChromaDB)

The reference implementation uses a **local persistent ChromaDB** (`chroma.sqlite3`
+ a segment directory). This is fine for a single API instance. For horizontal
scaling:

- Run ChromaDB in **client/server mode** (`chroma run --path /data`) and point
  `PetDatabase` at it, **or**
- Swap in a managed vector store (Qdrant, pgvector, Pinecone). The only interface
  used is "add embedding + metadata" and "cosine top-k with a `where` filter", so
  the swap is small (`findmypet_db/main.py`).

Store the region/town in metadata so the **region gate** (see evaluation) can
filter candidates — it is the cheapest, largest precision win available.

---

## 5. Environment variables reference

| Variable | Used by | Purpose |
|---|---|---|
| `DETECTOR_WEIGHTS` | pipeline | path to YOLOv5-face weights |
| `EMBEDDER_WEIGHTS_DIR` | pipeline | dir containing `cat.pt`/`dog.pt` |
| `MATCH_THRESHOLD` | pipeline | cosine-distance accept threshold (default 0.27) |
| `DETECT_IMG_SIZE` | pipeline | detector input size (default 800) |
| `API_TOKEN` | api | bearer token required on every non-public endpoint; must equal the frontend's `VITE_API_TOKEN`. If unset, the API fails closed (503). |
| `R2_ENDPOINT_URL`, `R2_PUBLIC_ENDPOINT`, `R2_ACCESS_KEY`, `R2_SECRET_KEY`, `R2_BUCKET_NAME` | api | Cloudflare R2 storage |
| `VITE_API_BASE_URL`, `VITE_API_TOKEN` | web | API location + auth |
| `SMTP_*` | notifications | reunite email alerts (optional) |
