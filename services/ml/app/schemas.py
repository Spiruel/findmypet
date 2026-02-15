from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

PetType = Literal["cat", "dog"]


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    backend: str
    device: str
    yolo_weights_present: bool
    petface_weights: dict[str, bool]


class AnalyzedCandidate(BaseModel):
    id: str
    imageIndex: int
    faceIndex: int
    hasFace: bool
    confidence: float = Field(ge=0.0, le=1.0)
    bbox: list[float] | None = None
    landmarks: list[float] | None = None
    croppedBase64: str
    alignedBase64: str | None = None
    bodyBase64: str


class DetectAndAlignResponse(BaseModel):
    candidates: list[AnalyzedCandidate]
    warnings: list[str] = Field(default_factory=list)


class EmbedImageInput(BaseModel):
    alignedBase64: str | None = None
    bodyBase64: str
    hasFace: bool = True


class EmbedRequest(BaseModel):
    petType: PetType
    images: list[EmbedImageInput] = Field(min_length=1, max_length=10)


class EmbeddingVectorSet(BaseModel):
    face: list[float] | None = None
    body: list[float] | None = None


class EmbedResponse(BaseModel):
    backend: str
    images: list[EmbeddingVectorSet]
    prototype: EmbeddingVectorSet
