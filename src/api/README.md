# Python API client inventory

`pythonApi` in `pythonApi.ts` covers every route currently mounted by
`dataset_platform/main.py`: health, licenses, metadata, datasets/versions,
ingestion, clinical, MRI, and storage. It intentionally has no ML inference
method because the repository currently exposes ML training through `train.py`,
not a Python HTTP route.

The client sends `X-API-Key` only to routes that currently declare
`require_api_key` (ingestion and MRI). Configure `VITE_DATASET_PLATFORM_URL`
and `VITE_DATASET_PLATFORM_API_KEY`; do not place user auth cookies or secrets
in this client.

The new Python client uses concrete request and response types throughout.
The remaining UI-only `any` cases were removed from the API-facing code paths
in `App.tsx` and `WorkspaceModule.tsx`; those components still use the legacy
Express/Gemini fetch routes for now, but the typed client is ready for future
integration.
