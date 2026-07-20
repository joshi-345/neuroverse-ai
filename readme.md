

# NeuroVerse AI

NeuroVerse AI is a multimodal neuroscience research and decision-support interface built as a React + Express prototype with architecture documentation for a larger enterprise platform.

## Current Status

- Verified frontend experience with MRI, EEG, stress/emotion, neurodegenerative, BCI, and cellular modules
- Verified Express backend with health and status endpoints
- Verified local API endpoints for MRI AD segmentation, explainability, and integrated pipeline (`/api/mri/ad/infer`, `/api/mri/ad/explain`, `/api/mri/ad/pipeline`)
- Verified production build and local runtime
- Documented architecture coverage for neuroscience, ML baseline training, and research-focused explainability

## MRI AD Pipeline and Model Card

- Phase 4: hippocampus segmentation inference on synthetic NIfTI input
- Phase 5: explainability overlays and region metrics
- Phase 6: end-to-end MRI AD pipeline orchestration exposed as an API
- Phase 7 documentation includes synthetic training guidance, model card notes, and dataset source references

## Real Data Sources and Access

This repository does not contain licensed clinical imaging datasets. To reproduce with real MRI data, obtain access through the following sources:

- MSD Task04 Hippocampus: MICCAI Medical Segmentation Decathlon (MSD) website after agreeing to the task license
- OASIS AD vs CN: https://www.oasis-brains.org/ (registration and dataset terms acceptance required)
- ADNI: https://adni.loni.usc.edu/ (application, DUA, and institutional review required)

## Run Locally

Prerequisites: Node.js

1. Install dependencies:
   `npm.cmd install`
2. Optional: set `GEMINI_API_KEY` in `.env` to enable live Gemini-backed chat, reports, and research generation
3. Start the app:
   `npm.cmd run dev`
4. Verify the server:
   `curl.exe http://localhost:3000/api/health`

## Key Endpoints

- `GET /api/health`
- `GET /api/status`
- `POST /api/chat`
- `POST /api/generate-report`
- `POST /api/research`
- `POST /api/mri/ad/infer` — MRI AD segmentation inference endpoint for NeuroVerse Dataset Platform
- `POST /api/mri/ad/explain` — MRI AD explainability endpoint returning overlay path, feature contributions, region metrics, and disclaimer
- `POST /api/mri/ad/pipeline` — integrated MRI AD pipeline endpoint that performs segmentation, explainability, and returns base64 overlay imagery

## Training and Reproducibility

- Training is driven by `train.py` and `ml/configs/baseline.json`.
- Synthetic baseline data is generated automatically if no real dataset is supplied.
- Model cards are produced as part of training and include intended use, limitations, and safety notices.
- Reproducible verification tests are provided for Phase 4, Phase 5, Phase 6, and model training.

## Architecture Notes

The implementation is currently a verified research preview and documentation-first platform. The remaining work for a full enterprise-grade deployment is concentrated in real dataset ingestion, production-grade MLOps, full multimodal training pipelines, and regulated deployment workflows.

