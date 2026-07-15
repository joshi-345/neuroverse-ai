"""NeuroVerse Dataset Platform — FastAPI application entry point."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from dataset_platform.api.clinical import router as clinical_router
from dataset_platform.api.datasets import router as datasets_router, versions_router
from dataset_platform.api.ingestion import router as ingestion_router
from dataset_platform.api.licenses import router as licenses_router
from dataset_platform.api.metadata import router as metadata_router
from dataset_platform.api.mri import router as mri_router
from dataset_platform.api.patient_state import router as patient_state_router
from dataset_platform.api.patients import router as patients_router
from dataset_platform.api.storage import router as storage_router
from dataset_platform.configs.settings import settings
from dataset_platform.core.logging import setup_logging
from dataset_platform.database import initialize_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    setup_logging()
    initialize_database()
    yield


app = FastAPI(
    title="NeuroVerse Dataset Platform — EMDIP",
    description=(
        "Enterprise Multimodal Data Ingestion Platform for neuroscience "
        "research datasets. Supports DICOM, NIfTI, EDF, CSV, and JSON."
    ),
    version=settings.app_version,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

initialize_database()

# ── Middleware ─────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ────────────────────────────────────────────────────────────
app.include_router(clinical_router, prefix="/clinical", tags=["clinical"])
app.include_router(datasets_router, prefix="/datasets", tags=["datasets"])
# Retain the original public version URLs alongside the dataset-scoped API.
app.include_router(versions_router, prefix="/versions", tags=["dataset-versions"], include_in_schema=False)
app.include_router(ingestion_router, prefix="/ingestion", tags=["ingestion"])
app.include_router(licenses_router, prefix="/licenses", tags=["licenses"])
app.include_router(metadata_router, prefix="/metadata", tags=["metadata"])
app.include_router(mri_router, prefix="/mri", tags=["mri"])
app.include_router(patient_state_router, prefix="/patient-state", tags=["patient-state"])
app.include_router(patients_router, prefix="", tags=["patients"])
app.include_router(storage_router, prefix="/storage", tags=["storage"])


@app.get("/health")
async def health() -> JSONResponse:
    return JSONResponse({"status": "ok", "service": "dataset-platform", "version": settings.app_version})
