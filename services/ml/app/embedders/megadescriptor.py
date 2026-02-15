from __future__ import annotations

import threading
from typing import Any

import numpy as np
import torch
from PIL import Image

from app.config import settings
from app.embedders.base import BaseEmbedder


class MegaDescriptorEmbedder(BaseEmbedder):
    """BVRA MegaDescriptor animal Re-ID embedder via timm."""

    model_name = "megadescriptor"

    def __init__(self, model_id: str | None = None, device: str | None = None) -> None:
        self._model_id = model_id or settings.megadescriptor_model_id
        self._device = torch.device(device or settings.resolve_device())
        self._lock = threading.Lock()
        self._model: Any = None
        self._transform: Any = None

    def _ensure_loaded(self) -> None:
        if self._model is not None and self._transform is not None:
            return
        with self._lock:
            if self._model is not None and self._transform is not None:
                return
            try:
                import timm
                from timm.data import create_transform, resolve_model_data_config
            except ImportError as exc:
                raise RuntimeError(
                    "MegaDescriptor backend requires optional dependencies. "
                    "Install with `uv pip install -e '.[megadescriptor]'`."
                ) from exc

            model = timm.create_model(self._model_id, pretrained=True, num_classes=0)
            model = model.to(self._device)
            model.eval()
            data_config = resolve_model_data_config(model)
            transform = create_transform(**data_config, is_training=False)
            self._model = model
            self._transform = transform

    def warm_up(self) -> None:
        self._ensure_loaded()

    def _embed_single_rgb(self, img_rgb: np.ndarray, pet_type: str) -> np.ndarray:
        self._ensure_loaded()
        pil_img = Image.fromarray(img_rgb)
        tensor = self._transform(pil_img).unsqueeze(0).to(self._device)
        with torch.inference_mode():
            feat = self._model(tensor)
        return feat.squeeze(0).detach().cpu().numpy().astype(np.float32)
