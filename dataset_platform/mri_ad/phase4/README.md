Phase 4 — Inference API

This folder contains Phase 4 starter scaffolding for serving the trained
hippocampus segmentation model through the FastAPI app.

Files:
- `inference.py` — inference loader and predictor wrapper
- `api.py` — FastAPI integration for `/mri/ad/infer`
- `schemas.py` — request/response models for inference

Usage:
- Add the router into `dataset_platform/main.py` or `dataset_platform/api/mri.py`
- Run the smoke test:

    pytest -q dataset_platform/tests/test_mri_ad_phase4_api.py

Example:

- `POST /mri/ad/infer` with form fields `subject_id`, optional `session_id`, and file upload `file`
- Requires header `X-API-Key: neuroverse-dev-key`
