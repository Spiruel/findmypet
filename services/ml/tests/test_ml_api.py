from __future__ import annotations

from io import BytesIO
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image

from app.alignment import align_face_rgb
from app.body_cropper import PetBodyCropper, select_best_body_bbox
from app.config import MLSettings
from app.detector import PetFaceDetector
from app.embedders.base import BaseEmbedder
from app.embedders.pipeline import EmbeddingPipeline
from app.image_utils import (
    decode_base64_to_rgb,
    decode_upload_to_rgb,
    encode_rgb_to_jpeg_base64,
)
from app.main import app
from app.schemas import EmbedImageInput


def _make_solid_png_bytes(color: tuple[int, int, int, int], size: tuple[int, int] = (64, 48)) -> bytes:
    img = Image.new("RGBA", size, color)
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _make_exif_rotated_jpeg_bytes() -> bytes:
    # Create a wide 40x20 red/blue split image with EXIF Orientation=6 (rotate 90 CW -> 20x40)
    arr = np.zeros((20, 40, 3), dtype=np.uint8)
    arr[:, :20, 0] = 255  # left half red
    arr[:, 20:, 2] = 255  # right half blue
    img = Image.fromarray(arr, mode="RGB")
    exif = Image.Exif()
    exif[0x0112] = 6  # Rotate 90 CW
    buf = BytesIO()
    img.save(buf, format="JPEG", exif=exif)
    return buf.getvalue()


class _FakeEmbedder(BaseEmbedder):
    def __init__(self, model_name: str, base_vec: list[float]) -> None:
        self.model_name = model_name
        self._base = np.array(base_vec, dtype=np.float32)

    def _embed_single_rgb(self, img_rgb: np.ndarray, pet_type: str) -> np.ndarray:
        # Depend slightly on mean left vs right intensity so flip TTA actually averages two distinct vectors
        w = img_rgb.shape[1]
        left_mean = float(np.mean(img_rgb[:, : w // 2, 0]))
        right_mean = float(np.mean(img_rgb[:, w // 2 :, 0]))
        offset = np.array([left_mean * 0.001, right_mean * 0.001] + [0.0] * (len(self._base) - 2), dtype=np.float32)
        return self._base + offset


def test_rgb_bgr_channel_integrity() -> None:
    red_rgb = np.zeros((32, 32, 3), dtype=np.uint8)
    red_rgb[:, :, 0] = 255  # pure red in RGB

    b64 = encode_rgb_to_jpeg_base64(red_rgb, quality=98)
    decoded = decode_base64_to_rgb(b64)

    assert decoded.shape == (32, 32, 3)
    assert decoded[16, 16, 0] > 230
    assert decoded[16, 16, 2] < 25


def test_rgba_and_exif_orientation_decoding() -> None:
    rgba_bytes = _make_solid_png_bytes((20, 200, 40, 128), size=(50, 30))
    rgb = decode_upload_to_rgb(rgba_bytes)
    assert rgb.shape == (30, 50, 3)
    assert rgb.dtype == np.uint8

    rotated_bytes = _make_exif_rotated_jpeg_bytes()
    oriented = decode_upload_to_rgb(rotated_bytes)
    # Orientation=6 transposes 20x40 -> 40x20
    assert oriented.shape == (40, 20, 3)


def test_in_memory_alignment_shape() -> None:
    img_rgb = np.full((300, 300, 3), 120, dtype=np.uint8)
    landmarks = [100.0, 100.0, 200.0, 100.0, 150.0, 150.0, 120.0, 200.0, 180.0, 200.0]
    aligned = align_face_rgb(img_rgb, landmarks, pet_type="cat", size=224)
    assert aligned.shape == (224, 224, 3)
    assert aligned.dtype == np.uint8


def test_detector_returns_all_faces_and_body_fallback() -> None:
    img_rgb = np.full((256, 256, 3), 100, dtype=np.uint8)
    detector = PetFaceDetector(device="cpu")

    fake_two_faces = [
        {
            "bbox": [20.0, 20.0, 100.0, 100.0],
            "confidence": 0.91,
            "landmarks": [40.0, 45.0, 80.0, 45.0, 60.0, 65.0, 48.0, 82.0, 72.0, 82.0],
        },
        {
            "bbox": [140.0, 40.0, 220.0, 120.0],
            "confidence": 0.87,
            "landmarks": [160.0, 65.0, 200.0, 65.0, 180.0, 85.0, 168.0, 102.0, 192.0, 102.0],
        },
    ]

    with patch.object(detector, "_run_raw_inference", return_value=fake_two_faces):
        faces = detector.detect_and_align(img_rgb, pet_type="dog", image_index=0)
        assert len(faces) == 2
        assert all(f.has_face for f in faces)
        assert faces[0].face_index == 0
        assert faces[1].face_index == 1
        assert faces[0].aligned_rgb is not None and faces[0].aligned_rgb.shape == (224, 224, 3)

    with patch.object(detector, "_run_raw_inference", return_value=[]):
        fallback = detector.detect_and_align(img_rgb, pet_type="cat", image_index=1)
        assert len(fallback) == 1
        assert fallback[0].has_face is False
        assert fallback[0].aligned_rgb is None
        assert fallback[0].image_index == 1


def test_body_cropper_selects_face_matching_box_and_falls_back() -> None:
    chosen = select_best_body_bbox(
        boxes=[[10.0, 10.0, 90.0, 90.0], [150.0, 120.0, 240.0, 240.0]],
        confs=[0.95, 0.80],
        face_bbox=[180.0, 150.0, 210.0, 180.0],
    )
    assert chosen == [150.0, 120.0, 240.0, 240.0]

    img_rgb = np.full((256, 256, 3), 80, dtype=np.uint8)
    cropper = PetBodyCropper()
    with patch.object(cropper, "_predict_boxes", return_value=([[50.0, 40.0, 150.0, 160.0]], [0.91])):
        cropped = cropper.crop_body_rgb(img_rgb, face_bbox=[80.0, 60.0, 120.0, 100.0], margin=0.05)
        assert cropped.shape[0] < 256 and cropped.shape[1] < 256

    with patch.object(cropper, "_predict_boxes", return_value=([], [])):
        full = cropper.crop_body_rgb(img_rgb)
        assert full.shape == (256, 256, 3)


def test_body_flip_tta_independent_of_face_flip_tta() -> None:
    img = np.zeros((32, 32, 3), dtype=np.uint8)
    img[:, :16, 0] = 200
    b64 = encode_rgb_to_jpeg_base64(img)

    class _CountingEmbedder(_FakeEmbedder):
        def __init__(self, model_name: str, base_vec: list[float]) -> None:
            super().__init__(model_name, base_vec)
            self.calls = 0

        def _embed_single_rgb(self, img_rgb: np.ndarray, pet_type: str) -> np.ndarray:
            self.calls += 1
            return super()._embed_single_rgb(img_rgb, pet_type)

    cfg = MLSettings(
        embedder_backend="hybrid",
        hybrid_body_backend="dinov3",
        enable_flip_tta=True,
        enable_body_flip_tta=False,
    )
    face_emb = _CountingEmbedder("petface", [1.0, 0.0, 0.0, 0.0])
    body_emb = _CountingEmbedder("dinov3", [0.0, 1.0, 0.0, 0.0])
    pipe = EmbeddingPipeline(cfg=cfg, petface_embedder=face_emb, dinov3_embedder=body_emb)
    pipe.embed_images([EmbedImageInput(alignedBase64=b64, bodyBase64=b64, hasFace=True)], pet_type="cat")

    assert face_emb.calls == 2  # flip TTA enabled for face
    assert body_emb.calls == 1  # flip TTA disabled for DINOv3 body


def test_flip_tta_and_hybrid_prototype_pipeline() -> None:
    img1 = np.zeros((32, 32, 3), dtype=np.uint8)
    img1[:, :16, 0] = 200
    img2 = np.zeros((32, 32, 3), dtype=np.uint8)
    img2[:, 16:, 0] = 200

    b64_1 = encode_rgb_to_jpeg_base64(img1)
    b64_2 = encode_rgb_to_jpeg_base64(img2)

    cfg = MLSettings(
        embedder_backend="hybrid",
        hybrid_body_backend="dinov3",
        enable_flip_tta=True,
    )
    fake_face = _FakeEmbedder("petface", [1.0, 0.0, 0.0, 0.0])
    fake_body = _FakeEmbedder("dinov3", [0.0, 1.0, 0.0, 0.0])
    pipeline = EmbeddingPipeline(
        cfg=cfg,
        petface_embedder=fake_face,
        dinov3_embedder=fake_body,
    )

    per_image, prototype = pipeline.embed_images(
        [
            EmbedImageInput(alignedBase64=b64_1, bodyBase64=b64_1, hasFace=True),
            EmbedImageInput(alignedBase64=None, bodyBase64=b64_2, hasFace=False),
        ],
        pet_type="cat",
    )

    assert pipeline.backend_name == "hybrid:petface+dinov3"
    assert len(per_image) == 2
    assert per_image[0].face is not None and per_image[0].body is not None
    assert per_image[1].face is None and per_image[1].body is not None

    # Check unit norm on vectors & prototypes
    assert np.linalg.norm(per_image[0].face) == np.float32(1.0) or abs(np.linalg.norm(per_image[0].face) - 1.0) < 1e-5
    assert prototype.face is not None and abs(np.linalg.norm(prototype.face) - 1.0) < 1e-5
    assert prototype.body is not None and abs(np.linalg.norm(prototype.body) - 1.0) < 1e-5


def test_fastapi_endpoints_contract() -> None:
    client = TestClient(app)

    health_res = client.get("/health")
    assert health_res.status_code == 200
    health_data = health_res.json()
    assert "backend" in health_data
    assert "yolo_weights_present" in health_data

    png_bytes = _make_solid_png_bytes((255, 0, 0, 255), size=(64, 64))

    with patch("app.main.detector._run_raw_inference", return_value=[]):
        detect_res = client.post(
            "/v1/detect-and-align",
            data={"pet_type": "cat"},
            files=[("files", ("pet.png", png_bytes, "image/png"))],
        )
    assert detect_res.status_code == 200
    detect_data = detect_res.json()
    assert len(detect_data["candidates"]) == 1
    assert detect_data["candidates"][0]["hasFace"] is False
    assert len(detect_data["warnings"]) == 1

    body_b64 = detect_data["candidates"][0]["bodyBase64"]
    fake_face = _FakeEmbedder("petface", [1.0, 0.0, 0.0, 0.0])

    with patch("app.main.pipeline._petface", fake_face):
        embed_res = client.post(
            "/v1/embed",
            json={
                "petType": "cat",
                "images": [{"bodyBase64": body_b64, "hasFace": False}],
            },
        )
    assert embed_res.status_code == 200
    embed_data = embed_res.json()
    assert embed_data["backend"] == "petface"
    assert len(embed_data["images"]) == 1
    assert embed_data["prototype"]["face"] is not None
