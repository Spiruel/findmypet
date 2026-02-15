# Licensing

This repository combines original code with vendored third-party components that
carry **restrictive licences**. Read this before any commercial use.

## Original code

The FindMyPet wrapper code authored in this repository — `findmypet/`, `api/`,
`web/`, `app/`, `scrapers/`, `experiments/`, `findmypet_db/`, `scripts/`, `docs/` —
may be used under the terms you choose to apply, **subject to the upstream terms
below**, which you cannot override.

## Vendored components (their terms govern)

- **PetFace** (`PetFace/`) — models, code, and dataset are released by the authors
  for **non-commercial research use only**. See `PetFace/README.md` and the
  [paper](https://arxiv.org/abs/2407.13555). **A commercial deployment must
  replace the PetFace embedder with a model you are licensed to use** (e.g. one
  retrained on appropriately licensed data).
- **AnyFace / YOLOv5-face** (`AnyFace/`) — carries its own licence(s); YOLOv5-face
  derives from GPL-licensed YOLOv5. See `AnyFace/LICENSE` and
  `AnyFace/yolov5_face/LICENSE`.

## Practical summary

- **Research / personal / evaluation use:** fine as-is.
- **Commercial use:** you must swap out PetFace and satisfy the YOLOv5-face/AnyFace
  licence terms. The wrapper architecture is unaffected — only the model weights
  need replacing.
