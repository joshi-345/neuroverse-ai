<div align="center">
<img width="1200" height="475" alt="GHBanner" src="https://ai.google.dev/static/site-assets/images/share-ais-513315318.png" />
</div>

# NeuroVerse AI

NeuroVerse AI is a multimodal neuroscience research and decision-support interface built as a React + Express prototype with architecture documentation for a larger enterprise platform.

## Current Status

- Verified frontend experience with MRI, EEG, stress/emotion, neurodegenerative, BCI, and cellular modules
- Verified Express backend with health and status endpoints
- Verified production build and local runtime
- Documented architecture coverage for the requested neuroscience, ML, deep learning, XAI, backend, frontend, data, storage, and API phases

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

## Architecture Notes

The implementation is currently a verified research preview and documentation-first platform. The remaining work for a full enterprise-grade deployment is concentrated in real dataset ingestion, production-grade MLOps, full multimodal training pipelines, and regulated deployment workflows.

