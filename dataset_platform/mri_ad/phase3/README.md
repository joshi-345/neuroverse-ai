Phase 3 — Hippocampus segmentation pipeline (starter)

This folder contains starter scaffolding for Phase 3: training and evaluating
an MRI-based hippocampus segmentation model. The code is intentionally small
and self-contained so it can be iterated on quickly.

Files:
- `model.py` — lightweight `HippocampusSegmenter` wrapper (torch-based if available)
- `train.py` — small training loop that performs a single epoch over synthetic data
- `eval.py` — evaluation helpers (dice score)

Usage (dev):
Run the smoke test to verify the pipeline can import and run on synthetic data:

    pytest -q dataset_platform/tests/test_mri_ad_phase3.py
