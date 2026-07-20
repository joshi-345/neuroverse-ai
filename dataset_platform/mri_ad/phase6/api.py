from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from dataset_platform.configs.settings import settings
from dataset_platform.core.security import require_api_key, sanitise_filename
from dataset_platform.database import SessionLocal
from dataset_platform.models.clinical import AuditLog
from dataset_platform.mri_ad.phase5.schemas import ExplainabilityReport
from dataset_platform.mri_ad.phase6.pipeline import Phase6PipelineService

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/pipeline", response_model=ExplainabilityReport, status_code=201)
async def run_mri_ad_pipeline(
    file: UploadFile = File(...),
    subject_id: str = Form(...),
    session_id: str | None = Form(None),
    db: Session = Depends(get_db),
    _api_key: str = Depends(require_api_key),
):
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty file upload")

    upload_dir = Path(settings.ingestion_root_dir) / "phase6_pipeline"
    upload_dir.mkdir(parents=True, exist_ok=True)
    filename = sanitise_filename(file.filename or "input.nii.gz")
    input_path = upload_dir / filename
    input_path.write_bytes(data)

    service = Phase6PipelineService(storage_dir=str(upload_dir))
    report = service.run(input_path, subject_id=subject_id, session_id=session_id)

    db.add(
        AuditLog(
            message="mri-ad-pipeline:run",
            details={
                "subject_id": subject_id,
                "session_id": session_id,
                "input_file": filename,
                "segmentation_path": report.segmentation_path,
                "overlay_image_path": report.overlay_image_path,
            },
        )
    )
    db.commit()

    return report
