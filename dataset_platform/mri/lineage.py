from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from dataset_platform.mri.models import MRIPreprocessingJob


class LineageService:
    def __init__(self, db: Session):
        self.db = db

    def record(self, job: MRIPreprocessingJob, stage: str, output_path: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        lineage = {
            "id": str(uuid.uuid4()),
            "job_id": str(job.id),
            "stage": stage,
            "output_path": output_path,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "metadata": metadata or {},
        }
        existing = job.job_metadata or {}
        existing.setdefault("lineage", []).append(lineage)
        job.job_metadata = existing
        self.db.add(job)
        self.db.commit()
        return lineage
