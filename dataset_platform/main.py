from fastapi import FastAPI
from fastapi.responses import JSONResponse

from dataset_platform.api.datasets import router as datasets_router
from dataset_platform.api.ingestion import router as ingestion_router
from dataset_platform.api.licenses import router as licenses_router
from dataset_platform.api.metadata import router as metadata_router
from dataset_platform.api.storage import router as storage_router

app = FastAPI(title="NeuroVerse Dataset Platform", version="0.1.0")

app.include_router(datasets_router, prefix="/datasets", tags=["datasets"])
app.include_router(ingestion_router, prefix="/ingestion", tags=["ingestion"])
app.include_router(licenses_router, prefix="/licenses", tags=["licenses"])
app.include_router(metadata_router, prefix="/metadata", tags=["metadata"])
app.include_router(storage_router, prefix="/storage", tags=["storage"])


@app.get("/health")
async def health() -> JSONResponse:
    return JSONResponse({"status": "ok", "service": "dataset-platform"})
