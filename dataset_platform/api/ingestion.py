from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from dataset_platform.database import SessionLocal
from dataset_platform.repositories.ingestion_repository import IngestionRepository
from dataset_platform.services.ingestion_service import IngestionService

router = APIRouter()


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_service(db: Session = Depends(get_db)) -> IngestionService:
    repository = IngestionRepository(db)
    return IngestionService(repository)


@router.post("/upload", status_code=201)
async def upload_file(
    file: UploadFile = File(...),
    source: str | None = Form(None),
    service: IngestionService = Depends(get_service),
) -> dict[str, object]:
    return service.ingest_upload(file, source=source)


@router.post("/folder", status_code=201)
async def upload_folder(
    file: UploadFile = File(...),
    source: str | None = Form(None),
    service: IngestionService = Depends(get_service),
) -> dict[str, object]:
    return service.ingest_folder(file, source=source)


@router.get("/jobs")
async def list_jobs(service: IngestionService = Depends(get_service)) -> list[dict[str, object]]:
    return [{"job_id": str(job.id), "status": job.status, "job_type": job.job_type} for job in service.list_jobs()]


@router.get("/jobs/{job_id}")
async def get_job(job_id: UUID, service: IngestionService = Depends(get_service)) -> dict[str, object]:
    job = service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="job not found")
    return {"job_id": str(job.id), "status": job.status, "job_type": job.job_type, "progress": job.progress}


@router.get("/jobs/{job_id}/status")
async def get_job_status(job_id: UUID, service: IngestionService = Depends(get_service)) -> dict[str, object]:
    return service.get_status(job_id)


@router.post("/jobs/{job_id}/cancel")
async def cancel_job(job_id: UUID, service: IngestionService = Depends(get_service)) -> dict[str, object]:
    job = service.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="job not found")
    job.status = "cancelled"
    service.repository.update_job(job)
    return {"job_id": str(job.id), "status": "cancelled"}


@router.get("/jobs/{job_id}/logs")
async def get_logs(job_id: UUID, service: IngestionService = Depends(get_service)) -> list[dict[str, object]]:
    return []


@router.get("/jobs/{job_id}/metadata")
async def get_job_metadata(job_id: UUID, service: IngestionService = Depends(get_service)) -> dict[str, object]:
    return service.get_metadata(job_id)
