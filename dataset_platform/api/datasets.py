from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from dataset_platform.database import SessionLocal
from dataset_platform.repositories.dataset_repository import DatasetRepository
from dataset_platform.schemas.dataset import (
    DatasetCreate,
    DatasetOut,
    DatasetUpdate,
    DatasetVersionCreate,
    DatasetVersionOut,
    ManifestEntryOut,
)
from dataset_platform.services.dataset_service import DatasetService
from dataset_platform.validators.dataset_validator import DatasetValidator

router = APIRouter()
versions_router = APIRouter()


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_service(db: Session = Depends(get_db)) -> DatasetService:
    repository = DatasetRepository(db)
    validator = DatasetValidator()
    return DatasetService(repository, validator)


@router.get("", response_model=list[DatasetOut])
async def list_datasets(service: DatasetService = Depends(get_service)) -> list[DatasetOut]:
    return service.list_datasets()


@router.get("/{dataset_id}", response_model=DatasetOut)
async def get_dataset(dataset_id: UUID, service: DatasetService = Depends(get_service)) -> DatasetOut:
    return service.get_dataset(dataset_id)


@router.post("", response_model=DatasetOut, status_code=201)
async def create_dataset(payload: DatasetCreate, service: DatasetService = Depends(get_service)) -> DatasetOut:
    return service.create_dataset(payload.model_dump())


@router.put("/{dataset_id}", response_model=DatasetOut)
async def update_dataset(dataset_id: UUID, payload: DatasetUpdate, service: DatasetService = Depends(get_service)) -> DatasetOut:
    return service.update_dataset(dataset_id, payload.model_dump(exclude_unset=True))


@router.delete("/{dataset_id}", status_code=204)
async def delete_dataset(dataset_id: UUID, service: DatasetService = Depends(get_service)) -> Response:
    service.delete_dataset(dataset_id)
    return Response(status_code=204)


@router.post("/{dataset_id}/validate")
async def validate_dataset(dataset_id: UUID, service: DatasetService = Depends(get_service)) -> dict[str, object]:
    return service.validate_dataset(dataset_id)


@router.get("/{dataset_id}/versions", response_model=list[DatasetVersionOut])
async def list_versions(dataset_id: UUID, service: DatasetService = Depends(get_service)) -> list[DatasetVersionOut]:
    return service.list_versions(dataset_id)


@router.post("/{dataset_id}/versions", response_model=DatasetVersionOut, status_code=201)
async def create_version(dataset_id: UUID, payload: DatasetVersionCreate, service: DatasetService = Depends(get_service)) -> DatasetVersionOut:
    return service.create_version(dataset_id, payload.model_dump())


@router.get("/versions/{version_id}", response_model=DatasetVersionOut)
@versions_router.get("/{version_id}", response_model=DatasetVersionOut)
async def get_version(version_id: UUID, service: DatasetService = Depends(get_service)) -> DatasetVersionOut:
    return service.get_version(version_id)


@router.get("/versions/{version_id}/manifest", response_model=dict[str, object])
@versions_router.get("/{version_id}/manifest", response_model=dict[str, object])
async def get_version_manifest(version_id: UUID, service: DatasetService = Depends(get_service)) -> dict[str, object]:
    entries = service.get_version_manifest(version_id)
    return {"version_id": str(version_id), "files": [entry.__dict__ for entry in entries]}


@router.get("/{dataset_id}/lineage")
async def get_lineage(dataset_id: UUID, service: DatasetService = Depends(get_service)) -> dict[str, object]:
    return service.get_lineage(dataset_id)


@router.get("/{dataset_id}/provenance")
async def get_provenance(dataset_id: UUID, service: DatasetService = Depends(get_service)) -> dict[str, object]:
    return service.get_provenance(dataset_id)


@router.get("/versions/{version_id}/compare/{other_version}")
@versions_router.get("/{version_id}/compare/{other_version}")
async def compare_versions(version_id: UUID, other_version: UUID, service: DatasetService = Depends(get_service)) -> dict[str, object]:
    return service.compare_versions(version_id, other_version)


@router.get("/versions/{version_id}/history")
@versions_router.get("/{version_id}/history")
async def get_history(version_id: UUID, service: DatasetService = Depends(get_service)) -> dict[str, object]:
    return service.get_history(version_id)


@router.post("/versions/{version_id}/publish", response_model=DatasetVersionOut)
@versions_router.post("/{version_id}/publish", response_model=DatasetVersionOut)
async def publish_version(version_id: UUID, service: DatasetService = Depends(get_service)) -> DatasetVersionOut:
    return service.publish_version(version_id)


@router.post("/versions/{version_id}/archive", response_model=DatasetVersionOut)
@versions_router.post("/{version_id}/archive", response_model=DatasetVersionOut)
async def archive_version(version_id: UUID, service: DatasetService = Depends(get_service)) -> DatasetVersionOut:
    return service.archive_version(version_id)
