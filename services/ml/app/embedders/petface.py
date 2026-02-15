from __future__ import annotations

import sys
import threading

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image
from torchvision import transforms

from app.config import SERVICE_ROOT, settings
from app.embedders.base import BaseEmbedder


class PetFaceEmbedder(BaseEmbedder):
    """Cached PetFace ArcFace embedder supporting cat/dog pretrained checkpoints."""

    model_name = "petface"

    def __init__(self, device: str | None = None) -> None:
        self._device = torch.device(device or settings.resolve_device())
        self._lock = threading.Lock()
        self._models: dict[str, torch.nn.Module] = {}
        self._transform = transforms.Compose(
            [
                transforms.Resize((224, 224)),
                transforms.ToTensor(),
                transforms.Normalize(
                    mean=(0.485, 0.456, 0.406),
                    std=(0.229, 0.224, 0.225),
                ),
            ]
        )

    def _ensure_petface_path(self) -> None:
        petface_src = str(SERVICE_ROOT / "vendor" / "PetFace" / "src")
        if petface_src not in sys.path:
            sys.path.insert(0, petface_src)

    def _get_model(self, pet_type: str) -> torch.nn.Module:
        key = pet_type.lower()
        if key in self._models:
            return self._models[key]

        with self._lock:
            if key in self._models:
                return self._models[key]

            weights_path = settings.petface_weights_dir / f"{key}.pt"
            if not weights_path.exists():
                raise RuntimeError(
                    f"PetFace weights not found at {weights_path}. "
                    "Run `uv run python scripts/download_weights.py` or set EMBEDDER_BACKEND=dinov3 / megadescriptor."
                )

            self._ensure_petface_path()
            from backbones import get_model  # type: ignore[import-not-found]

            backbone = settings.petface_backbone
            model = get_model(backbone, dropout=0.0, fp16=False, num_features=512)
            checkpoint = torch.load(str(weights_path), map_location="cpu", weights_only=False)
            state_dict = checkpoint.get("state_dict_backbone", checkpoint)
            model.load_state_dict(state_dict)
            model = model.to(self._device)
            model.eval()
            self._models[key] = model
            return model

    def warm_up(self) -> None:
        for pet_type in ("cat", "dog"):
            weights_path = settings.petface_weights_dir / f"{pet_type}.pt"
            if weights_path.exists():
                self._get_model(pet_type)

    def _embed_single_rgb(self, img_rgb: np.ndarray, pet_type: str) -> np.ndarray:
        model = self._get_model(pet_type)
        pil_img = Image.fromarray(img_rgb)
        tensor = self._transform(pil_img).unsqueeze(0).to(self._device)
        with torch.inference_mode():
            features = model(tensor)
            normalized = F.normalize(features, p=2, dim=1)
        return normalized.squeeze(0).detach().cpu().numpy().astype(np.float32)
