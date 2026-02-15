from __future__ import annotations

import base64
from io import BytesIO

import cv2
import numpy as np
from PIL import Image, ImageOps


def decode_upload_to_rgb(data: bytes) -> np.ndarray:
    """Decode uploaded image bytes into an EXIF-oriented RGB uint8 numpy array."""
    with Image.open(BytesIO(data)) as img:
        oriented = ImageOps.exif_transpose(img)
        rgb = oriented.convert("RGB")
        return np.asarray(rgb, dtype=np.uint8)


def decode_base64_to_rgb(b64: str) -> np.ndarray:
    """Decode a raw or data-URI base64 string into an RGB uint8 numpy array."""
    payload = b64.split(",", 1)[1] if "," in b64 else b64
    raw = base64.b64decode(payload)
    return decode_upload_to_rgb(raw)


def encode_rgb_to_jpeg_base64(img_rgb: np.ndarray, quality: int = 92) -> str:
    """Encode an RGB uint8 numpy array as JPEG base64 (converting RGB -> BGR for OpenCV)."""
    if img_rgb.ndim != 3 or img_rgb.shape[2] != 3:
        raise ValueError(f"Expected HxWx3 RGB array, got shape {img_rgb.shape}")
    bgr = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)
    ok, buf = cv2.imencode(".jpg", bgr, [int(cv2.IMWRITE_JPEG_QUALITY), quality])
    if not ok:
        raise RuntimeError("Failed to JPEG-encode image")
    return base64.b64encode(buf.tobytes()).decode("utf-8")


def crop_with_margin(
    img_rgb: np.ndarray, bbox: list[float], margin: float = 0.15
) -> np.ndarray:
    """Crop bbox [x1, y1, x2, y2] from an RGB image with proportional margin clamping."""
    h, w = img_rgb.shape[:2]
    x1, y1, x2, y2 = bbox
    bw = max(1.0, x2 - x1)
    bh = max(1.0, y2 - y1)

    cx1 = max(0, int(np.floor(x1 - bw * margin)))
    cy1 = max(0, int(np.floor(y1 - bh * margin)))
    cx2 = min(w, int(np.ceil(x2 + bw * margin)))
    cy2 = min(h, int(np.ceil(y2 + bh * margin)))

    if cx2 <= cx1 or cy2 <= cy1:
        return img_rgb.copy()
    return img_rgb[cy1:cy2, cx1:cx2].copy()
