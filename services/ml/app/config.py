from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

SERVICE_ROOT = Path(__file__).resolve().parent.parent


class MLSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    ml_host: str = "0.0.0.0"
    ml_port: int = 8001
    ml_device: str = "auto"

    embedder_backend: Literal["petface", "dinov3", "megadescriptor", "hybrid"] = "petface"
    petface_backbone: str = "r50"
    hybrid_body_backend: Literal["megadescriptor", "dinov3"] = "dinov3"

    dinov3_model_id: str = "facebook/dinov3-vitb16-pretrain-lvd1689m"
    megadescriptor_model_id: str = "hf-hub:BVRA/MegaDescriptor-L-384"

    yolo_weights_path: Path = (
        SERVICE_ROOT / "vendor" / "AnyFace" / "yolov5_face" / "weights" / "yolov5l6_best.pt"
    )
    yolo_root_dir: Path = SERVICE_ROOT / "vendor" / "AnyFace" / "yolov5_face"
    petface_weights_dir: Path = SERVICE_ROOT / "vendor" / "PetFace" / "pretrained"
    petface_keypoints_dir: Path = SERVICE_ROOT / "vendor" / "PetFace" / "keypoints"

    yolo_img_size: int = 800
    yolo_conf_thres: float = 0.25
    yolo_iou_thres: float = 0.50

    enable_yolo_body_crop: bool = True
    yolo_body_model: str = "yolo11n.pt"
    yolo_body_weights_path: Path = SERVICE_ROOT / "weights" / "yolo11n.pt"
    yolo_body_conf_thres: float = 0.20

    enable_flip_tta: bool = True
    enable_body_flip_tta: bool = False
    enable_body_fallback: bool = True
    preload_models: bool = False
    hf_token: str | None = None

    def resolve_device(self) -> str:
        if self.ml_device != "auto":
            return self.ml_device
        import torch

        if torch.cuda.is_available():
            return "cuda"
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return "mps"
        return "cpu"


settings = MLSettings()
