from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from dataset_platform.core.security import require_api_key
from dataset_platform.database import SessionLocal
from dataset_platform.mri.service import MRIPreprocessingService
from dataset_platform.mri_ad.phase4.api import router as phase4_router
from dataset_platform.mri_ad.phase5.api import router as phase5_router
from dataset_platform.mri_ad.phase6.api import router as phase6_router

router = APIRouter()
router.include_router(phase4_router, prefix="/ad", tags=["mri-ad"])
router.include_router(phase5_router, prefix="/ad", tags=["mri-ad-explainability"])
router.include_router(phase6_router, prefix="/ad", tags=["mri-ad-pipeline"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/preprocess", status_code=201)
async def preprocess_mri(
    file: UploadFile = File(...),
    subject_id: str | None = Form(None),
    session_id: str | None = Form(None),
    profile: str | None = Form(None),
    db: Session = Depends(get_db),
    _api_key: str = Depends(require_api_key),
):
    service = MRIPreprocessingService(db)
    result = service.preprocess(file, subject_id=subject_id, session_id=session_id, profile=profile)
    return result


@router.post("/batch", status_code=201)
def batch_preprocess_mri(
    files: list[UploadFile] = File(...),
    profile: str | None = Form(None),
    db: Session = Depends(get_db),
    _api_key: str = Depends(require_api_key),
):
    service = MRIPreprocessingService(db)
    return service.batch_preprocess(files, profile=profile)


@router.get("/jobs")
def list_jobs(db: Session = Depends(get_db), _api_key: str = Depends(require_api_key)):
    from dataset_platform.mri.models import MRIPreprocessingJob

    jobs = db.query(MRIPreprocessingJob).order_by(MRIPreprocessingJob.created_at.desc()).all()
    return [{"job_id": str(job.id), "status": job.status, "profile": job.profile} for job in jobs]


@router.get("/jobs/{job_id}")
def get_job(job_id: str, db: Session = Depends(get_db), _api_key: str = Depends(require_api_key)):
    from dataset_platform.mri.models import MRIPreprocessingJob

    job = db.query(MRIPreprocessingJob).filter(MRIPreprocessingJob.id == job_id).one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="job not found")
    return {"job_id": str(job.id), "status": job.status, "profile": job.profile, "metadata": job.job_metadata}


@router.get("/metadata/{job_id}")
def get_metadata(job_id: str, db: Session = Depends(get_db), _api_key: str = Depends(require_api_key)):
    from dataset_platform.mri.models import MRIMetadataRecord

    record = db.query(MRIMetadataRecord).filter(MRIMetadataRecord.job_id == job_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="metadata not found")
    return {
        "job_id": job_id,
        "subject_id": record.subject_id,
        "session_id": record.session_id,
        "modality": record.modality,
        "dimensions": record.dimensions,
        "voxel_spacing": record.voxel_spacing,
        "affine": record.affine,
        "orientation": record.orientation,
    }
