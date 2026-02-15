from __future__ import annotations

import numpy as np

from app.config import MLSettings, settings
from app.embedders.base import BaseEmbedder, average_embeddings_np
from app.embedders.dinov3 import DINOv3Embedder
from app.embedders.megadescriptor import MegaDescriptorEmbedder
from app.embedders.petface import PetFaceEmbedder
from app.image_utils import decode_base64_to_rgb
from app.schemas import EmbeddingVectorSet, EmbedImageInput


class EmbeddingPipeline:
    """Routes embedding extraction according to configured backend (petface/dinov3/megadescriptor/hybrid)."""

    def __init__(
        self,
        cfg: MLSettings | None = None,
        petface_embedder: BaseEmbedder | None = None,
        dinov3_embedder: BaseEmbedder | None = None,
        megadescriptor_embedder: BaseEmbedder | None = None,
    ) -> None:
        self._cfg = cfg or settings
        self._petface = petface_embedder or PetFaceEmbedder()
        self._dinov3 = dinov3_embedder or DINOv3Embedder()
        self._megadescriptor = megadescriptor_embedder or MegaDescriptorEmbedder()

    @property
    def backend_name(self) -> str:
        if self._cfg.embedder_backend == "hybrid":
            return f"hybrid:petface+{self._cfg.hybrid_body_backend}"
        return self._cfg.embedder_backend

    def _body_embedder(self) -> BaseEmbedder:
        if self._cfg.hybrid_body_backend == "dinov3":
            return self._dinov3
        return self._megadescriptor

    def warm_up(self) -> None:
        backend = self._cfg.embedder_backend
        if backend == "petface":
            self._petface.warm_up()
        elif backend == "dinov3":
            self._dinov3.warm_up()
        elif backend == "megadescriptor":
            self._megadescriptor.warm_up()
        elif backend == "hybrid":
            self._petface.warm_up()
            self._body_embedder().warm_up()

    def embed_images(
        self,
        images: list[EmbedImageInput],
        pet_type: str,
    ) -> tuple[list[EmbeddingVectorSet], EmbeddingVectorSet]:
        flip_tta = self._cfg.enable_flip_tta
        body_flip_tta = self._cfg.enable_body_flip_tta
        backend = self._cfg.embedder_backend

        per_image_results: list[EmbeddingVectorSet] = []
        face_vectors: list[np.ndarray] = []
        body_vectors: list[np.ndarray] = []

        for item in images:
            body_rgb = decode_base64_to_rgb(item.bodyBase64)
            aligned_rgb = (
                decode_base64_to_rgb(item.alignedBase64)
                if item.alignedBase64
                else None
            )

            face_vec: np.ndarray | None = None
            body_vec: np.ndarray | None = None

            if backend == "petface":
                target_rgb = aligned_rgb if (item.hasFace and aligned_rgb is not None) else body_rgb
                face_vec = self._petface.embed_rgb(target_rgb, pet_type=pet_type, flip_tta=flip_tta)
            elif backend == "dinov3":
                body_vec = self._dinov3.embed_rgb(
                    body_rgb, pet_type=pet_type, flip_tta=body_flip_tta
                )
            elif backend == "megadescriptor":
                body_vec = self._megadescriptor.embed_rgb(
                    body_rgb, pet_type=pet_type, flip_tta=flip_tta
                )
            elif backend == "hybrid":
                if item.hasFace and aligned_rgb is not None:
                    face_vec = self._petface.embed_rgb(
                        aligned_rgb, pet_type=pet_type, flip_tta=flip_tta
                    )
                body_flip = (
                    body_flip_tta
                    if self._cfg.hybrid_body_backend == "dinov3"
                    else flip_tta
                )
                body_vec = self._body_embedder().embed_rgb(
                    body_rgb, pet_type=pet_type, flip_tta=body_flip
                )

            if face_vec is not None:
                face_vectors.append(face_vec)
            if body_vec is not None:
                body_vectors.append(body_vec)

            per_image_results.append(
                EmbeddingVectorSet(
                    face=face_vec.tolist() if face_vec is not None else None,
                    body=body_vec.tolist() if body_vec is not None else None,
                )
            )

        proto_face = average_embeddings_np(face_vectors)
        proto_body = average_embeddings_np(body_vectors)

        prototype = EmbeddingVectorSet(
            face=proto_face.tolist() if proto_face is not None else None,
            body=proto_body.tolist() if proto_body is not None else None,
        )
        return per_image_results, prototype
