from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
import skimage.transform

from app.config import settings


@lru_cache(maxsize=4)
def _load_target_keypoints(pet_type: str, keypoints_dir: Path) -> np.ndarray:
    path = keypoints_dir / f"{pet_type.lower()}.npy"
    if not path.exists():
        raise FileNotFoundError(f"Keypoint template not found: {path}")
    return np.load(path).reshape((5, 2)).astype(np.float64)


def align_face_rgb(
    img_rgb: np.ndarray,
    landmarks: list[float] | np.ndarray,
    pet_type: str,
    size: int = 224,
    keypoints_dir: Path | None = None,
) -> np.ndarray:
    """Warp an RGB image in-memory to canonical 5-point PetFace alignment."""
    kp_dir = keypoints_dir or settings.petface_keypoints_dir
    src = _load_target_keypoints(pet_type, kp_dir)
    if size != 224:
        src = src * (size / 224.0)

    tgt = np.asarray(landmarks, dtype=np.float64).reshape((5, 2))
    if hasattr(skimage.transform.SimilarityTransform, "from_estimate"):
        simtf = skimage.transform.SimilarityTransform.from_estimate(tgt, src)
        estimated = bool(np.all(np.isfinite(simtf.params)))
    else:
        simtf = skimage.transform.SimilarityTransform()
        estimated = simtf.estimate(tgt, src)
    if not estimated:
        return cv2.resize(img_rgb, (size, size), interpolation=cv2.INTER_AREA)

    matrix = simtf.params.copy()
    return cv2.warpPerspective(img_rgb, matrix, (size, size), flags=cv2.INTER_AREA)
