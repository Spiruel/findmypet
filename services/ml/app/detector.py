from __future__ import annotations

import sys
import threading
import uuid
from dataclasses import dataclass
from typing import Any

import cv2
import numpy as np
import torch

from app.alignment import align_face_rgb
from app.body_cropper import PetBodyCropper
from app.config import settings
from app.image_utils import crop_with_margin


@dataclass
class DetectedFaceResult:
    candidate_id: str
    image_index: int
    face_index: int
    has_face: bool
    confidence: float
    bbox: list[float] | None
    landmarks: list[float] | None
    cropped_rgb: np.ndarray
    aligned_rgb: np.ndarray | None
    body_rgb: np.ndarray


def _scale_coords_landmarks(
    img1_shape: tuple[int, ...],
    coords: torch.Tensor,
    img0_shape: tuple[int, ...],
) -> torch.Tensor:
    gain = min(img1_shape[0] / img0_shape[0], img1_shape[1] / img0_shape[1])
    pad = (
        (img1_shape[1] - img0_shape[1] * gain) / 2,
        (img1_shape[0] - img0_shape[0] * gain) / 2,
    )
    coords[:, [0, 2, 4, 6, 8]] -= pad[0]
    coords[:, [1, 3, 5, 7, 9]] -= pad[1]
    coords[:, :10] /= gain
    for i in range(0, 10, 2):
        coords[:, i].clamp_(0, img0_shape[1])
        coords[:, i + 1].clamp_(0, img0_shape[0])
    return coords


class PetFaceDetector:
    """Thread-safe lazy-loaded YOLOv5-face detector with multi-face & body fallback."""

    def __init__(
        self,
        device: str | None = None,
        body_cropper: PetBodyCropper | None = None,
    ) -> None:
        self._device_name = device or settings.resolve_device()
        self._lock = threading.Lock()
        self._model: Any = None
        self._letterbox: Any = None
        self._check_img_size: Any = None
        self._nms_face: Any = None
        self._scale_coords: Any = None
        self._body_cropper = body_cropper or PetBodyCropper()

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        with self._lock:
            if self._model is not None:
                return
            yolo_root = str(settings.yolo_root_dir)
            if yolo_root not in sys.path:
                sys.path.insert(0, yolo_root)

            from models.experimental import attempt_load  # type: ignore[import-not-found]
            from utils.datasets import letterbox  # type: ignore[import-not-found]
            from utils.general import (  # type: ignore[import-not-found]
                check_img_size,
                non_max_suppression_face,
                scale_coords,
            )

            weights_path = settings.yolo_weights_path
            if not weights_path.exists():
                raise FileNotFoundError(f"YOLO face weights not found: {weights_path}")

            # YOLOv5-face is safer on CPU/CUDA; MPS can hit unsupported ops in older layers.
            yolo_device = "cuda" if self._device_name == "cuda" else "cpu"
            model = attempt_load(str(weights_path), map_location=torch.device(yolo_device))
            model.eval()

            self._yolo_device = torch.device(yolo_device)
            self._model = model
            self._letterbox = letterbox
            self._check_img_size = check_img_size
            self._nms_face = non_max_suppression_face
            self._scale_coords = scale_coords

    def warm_up(self) -> None:
        self._ensure_loaded()
        self._body_cropper.warm_up()

    def _run_raw_inference(self, img_rgb: np.ndarray) -> list[dict[str, Any]]:
        """Run YOLOv5-face on an RGB uint8 image and return normalized raw detections."""
        self._ensure_loaded()

        h0, w0 = img_rgb.shape[:2]
        img_size = settings.yolo_img_size
        r = img_size / max(h0, w0)
        if r != 1:
            interp = cv2.INTER_AREA if r < 1 else cv2.INTER_LINEAR
            resized = cv2.resize(img_rgb, (int(w0 * r), int(h0 * r)), interpolation=interp)
        else:
            resized = img_rgb

        stride = int(self._model.stride.max())
        checked_size = self._check_img_size(img_size, s=stride)
        padded = self._letterbox(resized, new_shape=checked_size)[0]
        chw = padded.transpose(2, 0, 1).copy()

        tensor = torch.from_numpy(chw).to(self._yolo_device).float() / 255.0
        if tensor.ndimension() == 3:
            tensor = tensor.unsqueeze(0)

        with torch.no_grad():
            pred = self._model(tensor)[0]
            dets = self._nms_face(pred, settings.yolo_conf_thres, settings.yolo_iou_thres)

        raw_detections: list[dict[str, Any]] = []
        for det in dets:
            if det is None or len(det) == 0:
                continue
            det = det.clone()
            det[:, :4] = self._scale_coords(tensor.shape[2:], det[:, :4], img_rgb.shape).round()
            det[:, 5:15] = _scale_coords_landmarks(
                tensor.shape[2:], det[:, 5:15], img_rgb.shape
            ).round()

            for j in range(det.size(0)):
                xyxy = [float(v) for v in det[j, :4].tolist()]
                conf = float(det[j, 4].item())
                landmarks = [float(v) for v in det[j, 5:15].tolist()]
                raw_detections.append(
                    {
                        "bbox": xyxy,
                        "confidence": max(0.0, min(1.0, conf)),
                        "landmarks": landmarks,
                    }
                )
        return raw_detections

    def detect_and_align(
        self,
        img_rgb: np.ndarray,
        pet_type: str,
        image_index: int = 0,
    ) -> list[DetectedFaceResult]:
        """Detect all pet faces in an RGB image, align each, or emit body fallback."""
        raw_detections = self._run_raw_inference(img_rgb)

        if not raw_detections:
            if not settings.enable_body_fallback:
                return []
            body_rgb = self._body_cropper.crop_body_rgb(img_rgb)
            return [
                DetectedFaceResult(
                    candidate_id=str(uuid.uuid4()),
                    image_index=image_index,
                    face_index=0,
                    has_face=False,
                    confidence=0.0,
                    bbox=None,
                    landmarks=None,
                    cropped_rgb=body_rgb.copy(),
                    aligned_rgb=None,
                    body_rgb=body_rgb,
                )
            ]

        results: list[DetectedFaceResult] = []
        for face_idx, det in enumerate(raw_detections):
            bbox = det["bbox"]
            landmarks = det["landmarks"]
            cropped = crop_with_margin(img_rgb, bbox, margin=0.18)
            aligned = align_face_rgb(img_rgb, landmarks, pet_type=pet_type, size=224)
            body_rgb = self._body_cropper.crop_body_rgb(img_rgb, face_bbox=bbox)
            results.append(
                DetectedFaceResult(
                    candidate_id=str(uuid.uuid4()),
                    image_index=image_index,
                    face_index=face_idx,
                    has_face=True,
                    confidence=det["confidence"],
                    bbox=bbox,
                    landmarks=landmarks,
                    cropped_rgb=cropped,
                    aligned_rgb=aligned,
                    body_rgb=body_rgb,
                )
            )
        return results
