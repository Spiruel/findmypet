#!/usr/bin/env python3
"""Download PetFace cat/dog pretrained checkpoints into vendor/PetFace/pretrained."""

from __future__ import annotations

import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

PRETRAINED_ZIP_URL = (
    "https://pub-2d89640887e54067916515ea99a74b81.r2.dev/findmypet_pretrained_catdog.zip"
)


def main() -> None:
    service_root = Path(__file__).resolve().parent.parent
    pretrained_dir = service_root / "vendor" / "PetFace" / "pretrained"
    pretrained_dir.mkdir(parents=True, exist_ok=True)

    cat_path = pretrained_dir / "cat.pt"
    dog_path = pretrained_dir / "dog.pt"

    if cat_path.exists() and dog_path.exists():
        print(f"Pretrained PetFace weights already exist in {pretrained_dir}")
        return

    print(f"Downloading PetFace cat/dog weights from {PRETRAINED_ZIP_URL}...")
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = Path(tmp_dir)
        zip_path = tmp / "pretrained.zip"
        urllib.request.urlretrieve(PRETRAINED_ZIP_URL, zip_path)

        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(tmp)

        for filename in ("cat.pt", "dog.pt"):
            candidates = list(tmp.rglob(filename))
            if not candidates:
                raise FileNotFoundError(f"Expected {filename} inside downloaded archive")
            shutil.copy2(candidates[0], pretrained_dir / filename)
            print(f"Saved {pretrained_dir / filename}")


if __name__ == "__main__":
    main()
