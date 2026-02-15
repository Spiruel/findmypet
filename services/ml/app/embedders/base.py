from __future__ import annotations

from abc import ABC, abstractmethod

import numpy as np


def l2_normalize_np(vec: np.ndarray) -> np.ndarray:
    vec = np.asarray(vec, dtype=np.float32).reshape(-1)
    norm = float(np.linalg.norm(vec))
    if norm == 0.0:
        return vec
    return (vec / norm).astype(np.float32)


def average_embeddings_np(vectors: list[np.ndarray]) -> np.ndarray | None:
    if not vectors:
        return None
    stacked = np.stack([np.asarray(v, dtype=np.float32).reshape(-1) for v in vectors], axis=0)
    mean = np.mean(stacked, axis=0)
    return l2_normalize_np(mean)


class BaseEmbedder(ABC):
    """Abstract base class for pet re-identification embedding extractors."""

    model_name: str

    @abstractmethod
    def _embed_single_rgb(self, img_rgb: np.ndarray, pet_type: str) -> np.ndarray:
        """Compute a raw 1D float32 embedding for a single RGB image."""

    def embed_rgb(
        self,
        img_rgb: np.ndarray,
        pet_type: str,
        flip_tta: bool = True,
    ) -> np.ndarray:
        """Compute an L2-normalized embedding, optionally averaging with horizontal flip TTA."""
        emb = l2_normalize_np(self._embed_single_rgb(img_rgb, pet_type))
        if not flip_tta:
            return emb
        flipped = np.ascontiguousarray(img_rgb[:, ::-1, :])
        emb_flipped = l2_normalize_np(self._embed_single_rgb(flipped, pet_type))
        return l2_normalize_np((emb + emb_flipped) * 0.5)

    def warm_up(self) -> None:
        """Optional hook to eagerly load weights into memory."""
        return None
