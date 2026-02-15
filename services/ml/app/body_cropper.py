from __future__ import annotations

import logging
import threading
from typing import Any

import numpy as np
from PIL import Image

from app.config import settings
from app.image_utils import crop_with_margin

logger = logging.getLogger(__name__)

# COCO class indices for cat (15) and dog (16)
PET_COCO_CLASSES = [15, 16]


def select_best_body_bbox(
    boxes: list[list[float]],
    confs: list[float],
    face_bbox: list[float] | None = None,
) -> list[float] | None:
    """Choose the pet bounding box best matching the detected face, or highest confidence."""
    if not boxes:
        return None
    if face_bbox is None:
        return [float(v) for v in boxes[int(np.argmax(confs))]]

    fx = 0.5 * (face_bbox[0] + face_bbox[2])
    fy = 0.5 * (face_bbox[1] + face_bbox[3])
    face_area = max(1.0, (face_bbox[2] - face_bbox[0]) * (face_bbox[3] - face_bbox[1]))

    best_score = -1.0
    chosen: list[float] | None = None
    for box, conf in zip(boxes, confs):
        contains = 1.0 if (box[0] <= fx <= box[2] and box[1] <= fy <= box[3]) else 0.0
        ix1 = max(box[0], face_bbox[0])
        iy1 = max(box[1], face_bbox[1])
        ix2 = min(box[2], face_bbox[2])
        iy2 = min(box[3], face_bbox[3])
        inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
        score = contains * 10.0 + (inter / face_area) + float(conf)
        if score > best_score:
            best_score = score
            chosen = [float(v) for v in box]
    return chosen


class PetBodyCropper:
    """Lazy-loaded YOLO11 cat/dog detector for tight background-free pet body crops."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._model: Any = None
        self._unavailable = False

    def _ensure_loaded(self) -> Any | None:
        if self._model is not None:
            return self._model
        if self._unavailable:
            return None
        with self._lock:
            if self._model is not None:
                return self._model
            if self._unavailable:
                return None
            try:
                from ultralytics import YOLO

                weights_path = settings.yolo_body_weights_path
                source = str(weights_path) if weights_path.exists() else settings.yolo_body_model
                self._model = YOLO(source)
                return self._model
            except (ImportError, OSError, RuntimeError, ValueError) as exc:
                logger.warning("YOLO11 body cropper unavailable (%s); using full image.", exc)
                self._unavailable = True
                return None

    def warm_up(self) -> None:
        if settings.enable_yolo_body_crop:
            self._ensure_loaded()

    def _predict_boxes(self, img_rgb: np.ndarray) -> tuple[list[list[float]], list[float]]:
        model = self._ensure_loaded()
        if model is None:
            return [], []
        res = model.predict(
            Image.fromarray(img_rgb),
            classes=PET_COCO_CLASSES,
            conf=settings.yolo_body_conf_thres,
            verbose=False,
        )[0]
        if res.boxes is None or len(res.boxes) == 0:
            return [], []
        boxes = res.boxes.xyxy.cpu().numpy().tolist()
        confs = res.boxes.conf.cpu().numpy().tolist()
        return boxes, confs

    def crop_body_rgb(
        self,
        img_rgb: np.ndarray,
        face_bbox: list[float] | None = None,
        margin: float = 0.05,
    ) -> np.ndarray:
        """Return a tight cat/dog body crop, or a copy of the full image on fallback."""
        if not settings.enable_yolo_body_crop:
            return img_rgb.copy()
        boxes, confs = self._predict_boxes(img_rgb)
        chosen = select_best_body_bbox(boxes, confs, face_bbox=face_bbox)
        if chosen is None:
            return img_rgb.copy()
        return crop_with_margin(img_rgb, chosen, margin=margin)
