from __future__ import annotations

import threading
from typing import Any

import numpy as np
import torch
from PIL import Image
from torchvision import transforms

from app.config import settings
from app.embedders.base import BaseEmbedder


class DINOv3Embedder(BaseEmbedder):
    """Meta DINOv3 self-supervised vision embedder via Hugging Face transformers."""

    model_name = "dinov3"

    def __init__(self, model_id: str | None = None, device: str | None = None) -> None:
        self._model_id = model_id or settings.dinov3_model_id
        self._device = torch.device(device or settings.resolve_device())
        self._lock = threading.Lock()
        self._processor: Any = None
        self._fallback_transform: Any = None
        self._model: Any = None

    def _load_processor_and_model(self, token: str | None) -> tuple[Any, Any, Any]:
        from transformers import AutoImageProcessor, AutoModel

        model: Any = None
        for local_only in (True, False):
            try:
                model = AutoModel.from_pretrained(
                    self._model_id,
                    token=None if local_only else token,
                    local_files_only=local_only,
                )
                break
            except OSError:
                if not local_only:
                    raise

        processor: Any = None
        for model_id, local_only in (
            (self._model_id, True),
            (self._model_id, False),
            ("facebook/dinov3-vits16-pretrain-lvd1689m", True),
        ):
            try:
                processor = AutoImageProcessor.from_pretrained(
                    model_id,
                    token=None if local_only else token,
                    local_files_only=local_only,
                )
                break
            except OSError:
                continue

        fallback_transform = None
        if processor is None:
            fallback_transform = transforms.Compose(
                [
                    transforms.Resize((224, 224)),
                    transforms.ToTensor(),
                    transforms.Normalize(
                        mean=(0.485, 0.456, 0.406),
                        std=(0.229, 0.224, 0.225),
                    ),
                ]
            )
        return processor, fallback_transform, model

    def _ensure_loaded(self) -> None:
        if self._model is not None and (
            self._processor is not None or self._fallback_transform is not None
        ):
            return
        with self._lock:
            if self._model is not None and (
                self._processor is not None or self._fallback_transform is not None
            ):
                return
            try:
                from transformers import AutoImageProcessor, AutoModel  # noqa: F401
            except ImportError as exc:
                raise RuntimeError(
                    "DINOv3 backend requires optional dependencies. "
                    "Install with `uv pip install -e '.[dinov3]'`."
                ) from exc

            token = settings.hf_token or None
            processor, fallback_transform, model = self._load_processor_and_model(token)
            model = model.to(self._device)
            model.eval()
            self._processor = processor
            self._fallback_transform = fallback_transform
            self._model = model

    def warm_up(self) -> None:
        self._ensure_loaded()

    def _embed_single_rgb(self, img_rgb: np.ndarray, pet_type: str) -> np.ndarray:
        self._ensure_loaded()
        pil_img = Image.fromarray(img_rgb)
        if self._processor is not None:
            inputs = self._processor(images=pil_img, return_tensors="pt")
            inputs = {k: v.to(self._device) for k, v in inputs.items()}
            call_kwargs = inputs
        else:
            tensor = self._fallback_transform(pil_img).unsqueeze(0).to(self._device)
            call_kwargs = {"pixel_values": tensor}

        with torch.inference_mode():
            outputs = self._model(**call_kwargs)
            if getattr(outputs, "pooler_output", None) is not None:
                feat = outputs.pooler_output
            else:
                feat = outputs.last_hidden_state[:, 0, :]
        return feat.squeeze(0).detach().cpu().numpy().astype(np.float32)
