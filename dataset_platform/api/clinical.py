from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from dataset_platform.database import SessionLocal
from dataset_platform.repositories.clinical_repository import ClinicalRepository
from dataset_platform.services.clinical_service import ClinicalService

router = APIRouter()


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_service(db: Session = Depends(get_db)) -> ClinicalService:
    repository = ClinicalRepository(db)
    return ClinicalService(repository)


@router.post("/import", status_code=201)
async def import_dataset(
    file: UploadFile = File(...),
    dataset_name: str = Form(...),
    source: str | None = Form(None),
    service: ClinicalService = Depends(get_service),
) -> dict[str, object]:
    return service.import_dataset(file, dataset_name=dataset_name, source=source)


@router.post("/clean")
async def clean_dataset(payload: dict[str, object], service: ClinicalService = Depends(get_service)) -> dict[str, object]:
    return service.clean_dataset(str(payload.get("job_id")), drop_duplicates=bool(payload.get("drop_duplicates", True)), fill_missing=str(payload.get("fill_missing", "median")))


@router.post("/encode")
async def encode_dataset(payload: dict[str, object], service: ClinicalService = Depends(get_service)) -> dict[str, object]:
    return service.encode_dataset(str(payload.get("job_id")), method=str(payload.get("method", "one-hot")))


@router.post("/scale")
async def scale_dataset(payload: dict[str, object], service: ClinicalService = Depends(get_service)) -> dict[str, object]:
    return service.scale_dataset(str(payload.get("job_id")), method=str(payload.get("method", "standard")))


@router.post("/validate")
async def validate_dataset(payload: dict[str, object], service: ClinicalService = Depends(get_service)) -> dict[str, object]:
    return service.validate_dataset(str(payload.get("job_id")))


@router.get("/jobs")
async def list_jobs(service: ClinicalService = Depends(get_service)) -> list[dict[str, object]]:
    return service.list_jobs()


@router.get("/results/{job_id}")
async def get_results(job_id: str, service: ClinicalService = Depends(get_service)) -> dict[str, object]:
    return {"job_id": job_id, "status": "completed"}


@router.get("/metadata/{job_id}")
async def get_metadata(job_id: str, service: ClinicalService = Depends(get_service)) -> dict[str, object]:
    return service.get_metadata(job_id)


@router.get("/qc/{job_id}")
async def get_qc(job_id: str, service: ClinicalService = Depends(get_service)) -> dict[str, object]:
    return service.get_qc(job_id)
