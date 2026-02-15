from __future__ import annotations

from contextlib import asynccontextmanager

import anyio
from fastapi import FastAPI, File, Form, HTTPException, UploadFile

from app.config import settings
from app.detector import PetFaceDetector
from app.embedders.pipeline import EmbeddingPipeline
from app.image_utils import decode_upload_to_rgb, encode_rgb_to_jpeg_base64
from app.schemas import (
    AnalyzedCandidate,
    DetectAndAlignResponse,
    EmbedRequest,
    EmbedResponse,
    HealthResponse,
    PetType,
)

detector = PetFaceDetector()
pipeline = EmbeddingPipeline()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.preload_models:
        await anyio.to_thread.run_sync(detector.warm_up)
        await anyio.to_thread.run_sync(pipeline.warm_up)
    yield


app = FastAPI(
    title="FindMyPet ML Service",
    version="1.0.0",
    lifespan=lifespan,
)


@app.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    cat_ok = (settings.petface_weights_dir / "cat.pt").exists()
    dog_ok = (settings.petface_weights_dir / "dog.pt").exists()
    yolo_ok = settings.yolo_weights_path.exists()

    needs_petface = settings.embedder_backend in ("petface", "hybrid")
    weights_ok = yolo_ok and (not needs_petface or (cat_ok and dog_ok))

    return HealthResponse(
        status="ok" if weights_ok else "degraded",
        backend=pipeline.backend_name,
        device=settings.resolve_device(),
        yolo_weights_present=yolo_ok,
        petface_weights={"cat": cat_ok, "dog": dog_ok},
    )


@app.post("/v1/detect-and-align", response_model=DetectAndAlignResponse)
async def detect_and_align(
    files: list[UploadFile] = File(...),
    pet_type: PetType = Form(...),
) -> DetectAndAlignResponse:
    if not files:
        raise HTTPException(status_code=400, detail="At least one image file is required")

    all_candidates: list[AnalyzedCandidate] = []
    warnings: list[str] = []

    for image_idx, upload in enumerate(files):
        raw = await upload.read()
        try:
            img_rgb = decode_upload_to_rgb(raw)
        except Exception as exc:
            raise HTTPException(
                status_code=400,
                detail=f"Failed to decode image {upload.filename or image_idx}: {exc}",
            ) from exc

        results = await anyio.to_thread.run_sync(
            detector.detect_and_align,
            img_rgb,
            pet_type,
            image_idx,
        )

        if not results:
            warnings.append(
                f"No pet face detected in image {upload.filename or image_idx + 1}."
            )
            continue

        for item in results:
            if not item.has_face:
                warnings.append(
                    f"No face detected in {upload.filename or f'image {image_idx + 1}'}; "
                    "using full-body fallback."
                )

            all_candidates.append(
                AnalyzedCandidate(
                    id=item.candidate_id,
                    imageIndex=item.image_index,
                    faceIndex=item.face_index,
                    hasFace=item.has_face,
                    confidence=item.confidence,
                    bbox=item.bbox,
                    landmarks=item.landmarks,
                    croppedBase64=encode_rgb_to_jpeg_base64(item.cropped_rgb),
                    alignedBase64=(
                        encode_rgb_to_jpeg_base64(item.aligned_rgb)
                        if item.aligned_rgb is not None
                        else None
                    ),
                    bodyBase64=encode_rgb_to_jpeg_base64(item.body_rgb),
                )
            )

    return DetectAndAlignResponse(candidates=all_candidates, warnings=warnings)


@app.post("/v1/embed", response_model=EmbedResponse)
async def embed(payload: EmbedRequest) -> EmbedResponse:
    try:
        per_image, prototype = await anyio.to_thread.run_sync(
            pipeline.embed_images,
            payload.images,
            payload.petType,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return EmbedResponse(
        backend=pipeline.backend_name,
        images=per_image,
        prototype=prototype,
    )
