from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from dataset_platform.database import SessionLocal
from dataset_platform.repositories.storage_repository import StorageRepository
from dataset_platform.schemas.storage import StorageObjectCreate, StorageObjectOut, StorageSearchResult
from dataset_platform.services.storage_service import StorageService

router = APIRouter()


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_service(db: Session = Depends(get_db)) -> StorageService:
    return StorageService(StorageRepository(db))


@router.post("/upload", response_model=StorageObjectOut, status_code=201)
async def upload_object(
    file: UploadFile = File(...),
    dataset_id: UUID = Form(...),
    version_id: UUID = Form(...),
    modality: str = Form(...),
    layer: str = Form(...),
    file_type: str = Form(...),
    disease_category: str | None = Form(None),
    license: str | None = Form(None),
    source: str | None = Form(None),
    citation: str | None = Form(None),
    service: StorageService = Depends(get_service),
) -> StorageObjectOut:
    payload = {
        "dataset_id": dataset_id,
        "version_id": version_id,
        "modality": modality,
        "layer": layer,
        "file_type": file_type,
        "disease_category": disease_category,
        "license": license,
        "source": source,
        "citation": citation,
    }
    return service.upload_object(file, payload)


@router.post("/objects/{object_id}/validate", response_model=StorageObjectOut)
async def validate_object(object_id: UUID, service: StorageService = Depends(get_service)) -> StorageObjectOut:
    return service.validate_object(object_id)


@router.get("/objects", response_model=StorageSearchResult)
async def list_objects(modality: str | None = None, service: StorageService = Depends(get_service)) -> StorageSearchResult:
    items = service.list_objects(modality)
    return StorageSearchResult(items=items, total=len(items))


@router.get("/objects/{object_id}/download")
async def download_object(object_id: UUID, service: StorageService = Depends(get_service)) -> Response:
    payload, content_type = service.download_object(object_id)
    return Response(content=payload, media_type=content_type)


@router.get("/structure")
async def storage_structure(service: StorageService = Depends(get_service)) -> dict[str, object]:
    return service.structure()
