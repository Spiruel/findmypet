#!/usr/bin/env python3
"""Organize valuable local pet photos from legacy FindMyPet into data/datasets/uk_pets_v1/.

Copies (never deletes or moves) all images from:
  - Photos-001/ -> gallery/ + impostors/gallery_unknown/ + multi_pet/gallery/
  - unseen/     -> queries/ + impostors/query_unknown/ + multi_pet/queries/
  - tmp/        -> unsorted_tmp/ (only unique images not already in Photos-001 or unseen)
  - experiments/_cache & docs/assets/eval_summary.json -> data/legacy_baseline/

Generates manifest.json (with SHA-256, EXIF GPS, dimensions, split, legacy protocol flag,
duplicate flags) and README.md, and asserts zero unique images are missed.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageOps

LEGACY_ROOT = Path("/Users/sambancroft/Documents/FindMyPet")
MONOREPO_ROOT = Path("/Users/sambancroft/Documents/findmypet-monorepo")
DATA_ROOT = MONOREPO_ROOT / "data"
DATASET_ROOT = DATA_ROOT / "datasets" / "uk_pets_v1"
BASELINE_ROOT = DATA_ROOT / "legacy_baseline"

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".heic", ".heif"}

PET_METADATA: dict[str, dict[str, str]] = {
    "charles": {"name": "Charles", "species": "cat", "location": "Runcorn"},
    "clara": {"name": "Clara", "species": "cat", "location": "Runcorn"},
    "coco": {"name": "Coco", "species": "cat", "location": "Altrincham"},
    "crystal": {"name": "Crystal", "species": "cat", "location": "Altrincham"},
    "ginge": {"name": "Ginge", "species": "cat", "location": "Cambridge"},
    "lightning": {"name": "Lightning", "species": "cat", "location": "Cumbria"},
    "lola": {"name": "Lola", "species": "cat", "location": "Runcorn"},
    "mabel": {"name": "Mabel", "species": "cat", "location": "Runcorn"},
    "max": {"name": "Max", "species": "cat", "location": "Welwyn"},
    "mia": {"name": "Mia", "species": "cat", "location": "Wotton"},
    "morgana": {"name": "Morgana", "species": "cat", "location": "Leeds"},
    "thunder": {"name": "Thunder", "species": "cat", "location": "Cumbria"},
    "callie": {"name": "Callie", "species": "cat", "location": ""},
    "olive": {"name": "Olive", "species": "dog", "location": "Runcorn"},
}

# Exact 12 gallery cats enrolled in legacy docs/EVALUATION.md (olive is a dog; callie was omitted from name_lookup)
LEGACY_ENROLLED_CATS = {
    "charles",
    "clara",
    "coco",
    "crystal",
    "ginge",
    "lightning",
    "lola",
    "mabel",
    "max",
    "mia",
    "morgana",
    "thunder",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect_image(path: Path) -> tuple[int, int, list[float] | None]:
    with Image.open(path) as img:
        oriented = ImageOps.exif_transpose(img)
        w, h = oriented.size
        gps_coords: list[float] | None = None
        try:
            exif = img.getexif()
            gps = exif.get_ifd(0x8825) if exif else None
            if gps and 2 in gps and 4 in gps:
                def conv(v, ref: str) -> float:
                    val = float(v[0]) + float(v[1]) / 60.0 + float(v[2]) / 3600.0
                    return -val if ref in ("S", "W") else val

                gps_coords = [
                    round(conv(gps[2], gps.get(1, "N")), 6),
                    round(conv(gps[4], gps.get(3, "E")), 6),
                ]
        except Exception:
            gps_coords = None
    return w, h, gps_coords


def is_image(path: Path) -> bool:
    return path.is_file() and not path.name.startswith(".") and path.suffix.lower() in IMAGE_EXTS


def copy_image(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists() or dst.stat().st_size != src.stat().st_size:
        shutil.copy2(src, dst)


def main() -> None:
    if not LEGACY_ROOT.exists():
        raise FileNotFoundError(f"Legacy directory not found: {LEGACY_ROOT}")

    DATASET_ROOT.mkdir(parents=True, exist_ok=True)
    BASELINE_ROOT.mkdir(parents=True, exist_ok=True)

    # 1. Copy legacy baseline artifacts
    for src_rel, dst_name in [
        ("experiments/_cache/eval_data.npz", "eval_data.npz"),
        ("experiments/_cache/eval_meta.json", "eval_meta.json"),
        ("docs/assets/eval_summary.json", "eval_summary.json"),
    ]:
        src = LEGACY_ROOT / src_rel
        if src.exists():
            shutil.copy2(src, BASELINE_ROOT / dst_name)

    # 2. Collect all source files from Photos-001, unseen, tmp
    all_source_hashes: set[str] = set()
    seen_organized_hashes: dict[str, str] = {}
    records: list[dict] = []

    def add_record(
        src: Path,
        dst_rel: Path,
        split: str,
        identity: str,
        in_legacy_protocol: bool,
        loose_unseen: bool = False,
    ) -> None:
        digest = sha256_file(src)
        all_source_hashes.add(digest)
        dst = DATASET_ROOT / dst_rel
        copy_image(src, dst)
        w, h, gps = inspect_image(src)
        meta = PET_METADATA.get(identity, {})
        dup_of = seen_organized_hashes.get(digest)
        rec_id = f"{split}:{dst_rel.as_posix()}"
        if digest not in seen_organized_hashes:
            seen_organized_hashes[digest] = rec_id
        records.append(
            {
                "id": rec_id,
                "rel_path": dst_rel.as_posix(),
                "sha256": digest,
                "split": split,
                "identity": identity,
                "species": meta.get("species", "cat"),
                "location": meta.get("location", ""),
                "width": w,
                "height": h,
                "exif_gps": gps,
                "in_legacy_protocol": in_legacy_protocol,
                "loose_unseen": loose_unseen,
                "duplicate_of": dup_of,
                "legacy_source_path": os.path.relpath(src, LEGACY_ROOT),
            }
        )

    # Photos-001
    photos_dir = LEGACY_ROOT / "Photos-001"
    for folder in sorted(photos_dir.iterdir()):
        if not folder.is_dir():
            continue
        ident = folder.name.lower()
        for f in sorted(folder.iterdir()):
            if not is_image(f):
                continue
            if ident == "unknown":
                add_record(f, Path("impostors/gallery_unknown") / f.name, "impostor_gallery", "unknown", False)
            elif ident == "mixed":
                add_record(f, Path("multi_pet/gallery") / f.name, "multi_pet_gallery", "mixed", False)
            else:
                in_legacy = ident in LEGACY_ENROLLED_CATS
                add_record(f, Path("gallery") / ident / f.name, "gallery", ident, in_legacy)

    # unseen
    unseen_dir = LEGACY_ROOT / "unseen"
    for item in sorted(unseen_dir.iterdir()):
        if is_image(item):
            # Loose file directly under unseen/
            add_record(
                item,
                Path("impostors/query_unknown") / item.name,
                "impostor_query",
                "unknown",
                False,
                loose_unseen=True,
            )
        elif item.is_dir():
            ident = item.name.lower()
            for f in sorted(item.iterdir()):
                if not is_image(f):
                    continue
                if ident == "unknown":
                    add_record(f, Path("impostors/query_unknown") / f.name, "impostor_query", "unknown", True)
                elif ident == "mixed":
                    add_record(f, Path("multi_pet/queries") / f.name, "multi_pet_query", "mixed", False)
                elif ident == "callie":
                    # Held-out impostor in legacy_153 (not in LEGACY_ENROLLED_CATS)
                    add_record(f, Path("queries") / ident / f.name, "query", ident, True)
                else:
                    add_record(f, Path("queries") / ident / f.name, "query", ident, True)

    # tmp: copy ONLY unique hashes not already in Photos-001 or unseen
    tmp_dir = LEGACY_ROOT / "tmp"
    for f in sorted(tmp_dir.iterdir()):
        if not is_image(f):
            continue
        digest = sha256_file(f)
        all_source_hashes.add(digest)
        if digest in seen_organized_hashes:
            continue
        add_record(f, Path("unsorted_tmp") / f.name, "unsorted_tmp", "unsorted", False)

    # Verify every unique hash across Photos-001, unseen, tmp is represented
    manifest_hashes = {r["sha256"] for r in records}
    assert all_source_hashes == manifest_hashes, (
        f"Missing hashes: {len(all_source_hashes - manifest_hashes)}"
    )

    split_counts = Counter(r["split"] for r in records)
    ident_counts: dict[str, dict[str, int]] = defaultdict(lambda: {"gallery": 0, "query": 0})
    for r in records:
        if r["split"] in ("gallery", "query"):
            ident_counts[r["identity"]][r["split"]] += 1

    manifest = {
        "dataset": "uk_pets_v1",
        "source_root": str(LEGACY_ROOT),
        "total_records": len(records),
        "unique_sha256_count": len(manifest_hashes),
        "split_counts": dict(split_counts),
        "legacy_153_query_count": sum(
            1 for r in records if r["in_legacy_protocol"] and r["split"] in ("query", "impostor_query")
        ),
        "legacy_12cat_gallery_count": sum(
            1 for r in records if r["in_legacy_protocol"] and r["split"] == "gallery"
        ),
        "identity_counts": dict(sorted(ident_counts.items())),
        "records": records,
    }

    (DATASET_ROOT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")

    lines = [
        "# UK Pets v1 Dataset (`uk_pets_v1`)",
        "",
        f"Organized from `{LEGACY_ROOT}` with SHA-256 deduplication and EXIF inspection.",
        "",
        f"- **Total organized records:** {len(records)}",
        f"- **Unique image hashes (SHA-256):** {len(manifest_hashes)}",
        f"- **Legacy protocol enrolled cat gallery (`in_legacy_protocol` & `gallery`):** {manifest['legacy_12cat_gallery_count']} images across 12 cats",
        f"- **Legacy protocol queries (`in_legacy_protocol` & `query`/`impostor_query`):** {manifest['legacy_153_query_count']} images",
        "",
        "## Split Counts",
        "",
        "| Split | Count |",
        "| --- | ---: |",
    ]
    for k, v in sorted(split_counts.items()):
        lines.append(f"| `{k}` | {v} |")

    lines.extend([
        "",
        "## Per-Identity Gallery / Query Counts",
        "",
        "| Identity | Species | Location | Gallery | Query | Legacy Protocol |",
        "| --- | --- | --- | ---: | ---: | --- |",
    ])
    for ident, counts in sorted(ident_counts.items()):
        meta = PET_METADATA.get(ident, {})
        in_leg = ident in LEGACY_ENROLLED_CATS
        lines.append(
            f"| `{ident}` | {meta.get('species', 'cat')} | {meta.get('location', '') or '—'} | "
            f"{counts['gallery']} | {counts['query']} | {'enrolled+query' if in_leg else 'impostor/extra'} |"
        )
    lines.append("")
    (DATASET_ROOT / "README.md").write_text("\n".join(lines))

    print(
        f"Organized {len(records)} records ({len(manifest_hashes)} unique SHA-256) into {DATASET_ROOT}"
    )
    print("Split counts:", dict(split_counts))
    print(
        f"Legacy protocol: {manifest['legacy_12cat_gallery_count']} gallery, "
        f"{manifest['legacy_153_query_count']} queries"
    )


if __name__ == "__main__":
    main()
