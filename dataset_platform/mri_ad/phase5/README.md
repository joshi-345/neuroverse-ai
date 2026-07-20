Phase 5 — Explainability Layer

This folder contains Phase 5 explainability components for MRI AD segmentation and classification.

Files:
- `explainability.py` — explainability generator that produces overlay images, region metrics, feature contributions, and a mandatory disclaimer
- `api.py` — FastAPI endpoint for `/mri/ad/explain`
- `schemas.py` — response schema for explainability reports

Usage:
- Add the router into `dataset_platform/api/mri.py` if not already included
- Send a multipart request with uploaded MRI file, `subject_id`, and optional `session_id`
- The response includes:
  - `segmentation_path`
  - `overlay_image_path`
  - `confidence`
  - `feature_importance`
  - `region_metrics`
  - `disclaimer`

Disclaimer:
- "Research prototype output — not a clinical diagnosis. For decision support and research purposes only."

Example run:

    python -m dataset_platform.mri_ad.phase5.example_run

This generates:
- `dataset_platform/mri_ad/phase5/example_output/example_input.nii`
- `dataset_platform/mri_ad/phase5/example_output/example_output.json`
- `dataset_platform/mri_ad/phase5/example_output/example-subject_example-session_overlay.png`
- `dataset_platform/mri_ad/phase5/example_output/segmentations/example-subject_example-session_seg.nii.gz`
