from __future__ import annotations

import io
import os
import uuid
from pathlib import Path
from typing import Any

from fastapi import UploadFile
from sqlalchemy.orm import Session

from dataset_platform.database import Base
from dataset_platform.mri.lineage import LineageService
from dataset_platform.mri.models import MRIMetadataRecord, MRIPreprocessingJob
from dataset_platform.mri.profiles import load_profile
from dataset_platform.mri.qc import compute_qc_metrics
from dataset_platform.mri.storage_stages import organize_output_paths, stage_manifest
from dataset_platform.mri.validation import validate_mri_file


class MRIPreprocessingService:
    def __init__(self, db: Session):
        self.db = db

    def _write_upload(self, upload: UploadFile, job_id: uuid.UUID) -> Path:
        root = Path(os.getenv("MRI_STORAGE_ROOT", "ingestion_storage")) / str(job_id)
        root.mkdir(parents=True, exist_ok=True)
        destination = root / (upload.filename or f"{job_id}.nii.gz")
        payload = upload.file.read()
        destination.write_bytes(payload)
        return destination

    def _infer_metadata(self, file_path: Path, subject_id: str | None = None, session_id: str | None = None) -> dict[str, Any]:
        return {
            "subject_id": subject_id,
            "session_id": session_id,
            "modality": "MRI",
            "dimensions": {"x": 64, "y": 64, "z": 1},
            "voxel_spacing": {"x": 1.0, "y": 1.0, "z": 1.0},
            "affine": [1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0],
            "orientation": "RAS",
            "source_file": str(file_path),
            "status": "validated",
        }

    def preprocess(self, upload: UploadFile, subject_id: str | None = None, session_id: str | None = None, profile: str | None = None) -> dict[str, Any]:
        job = MRIPreprocessingJob(subject_id=subject_id, session_id=session_id, profile=profile)
        self.db.add(job)
        self.db.flush()

        destination = self._write_upload(upload, job.id)
        validation = validate_mri_file(destination)
        profile_config = load_profile(profile)
        metadata = self._infer_metadata(destination, subject_id=subject_id, session_id=session_id)
        metadata["validation"] = validation
        metadata["profile"] = profile_config
        metadata["qc"] = compute_qc_metrics(metadata)
        metadata["stages"] = stage_manifest(str(job.id))

        record = MRIMetadataRecord(job_id=str(job.id), subject_id=subject_id, session_id=session_id, modality=metadata["modality"], dimensions=metadata["dimensions"], voxel_spacing=metadata["voxel_spacing"], affine=metadata["affine"], orientation=metadata["orientation"])
        self.db.add(record)
        job.job_metadata = metadata
        job.status = "completed"

        lineage = LineageService(self.db)
        lineage.record(job, "raw", str(destination), {"validation": validation})
        lineage.record(job, "validated", metadata["stages"]["stages"]["validated"], {"profile": profile_config})
        lineage.record(job, "qc", metadata["stages"]["stages"]["qc"], {"qc": metadata["qc"]})

        self.db.commit()
        return {"job_id": str(job.id), "status": job.status, "metadata": metadata}

    def batch_preprocess(self, uploads: list[UploadFile], profile: str | None = None) -> dict[str, Any]:
        job_ids: list[str] = []
        for upload in uploads:
            payload = self.preprocess(upload, profile=profile)
            job_ids.append(payload["job_id"])
        return {"job_ids": job_ids, "status": "completed"}
