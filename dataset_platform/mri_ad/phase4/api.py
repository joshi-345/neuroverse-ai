from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from pathlib import Path
from sqlalchemy.orm import Session

from dataset_platform.configs.settings import settings
from dataset_platform.core.security import require_api_key
from dataset_platform.database import SessionLocal
from dataset_platform.mri_ad.phase4.inference import Phase4InferenceService
from dataset_platform.mri_ad.phase4.schemas import InferenceResponse

router = APIRouter()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/infer", response_model=InferenceResponse, status_code=201)
async def infer_mri_segmentation(
    file: UploadFile = File(...),
    subject_id: str = Form(...),
    session_id: str | None = Form(None),
    db: Session = Depends(get_db),
    _api_key: str = Depends(require_api_key),
):
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty file upload")

    upload_dir = Path(settings.ingestion_root_dir) / "phase4_inference"
    upload_dir.mkdir(parents=True, exist_ok=True)
    input_path = upload_dir / (file.filename or "input.nii.gz")
    input_path.write_bytes(data)

    service = Phase4InferenceService(storage_dir=str(upload_dir / "outputs"))
    result = service.infer(input_path, subject_id=subject_id, session_id=session_id)
    return InferenceResponse(**result)
