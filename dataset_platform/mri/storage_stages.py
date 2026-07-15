from __future__ import annotations

import os
from pathlib import Path
from typing import Any

STAGES = ["raw", "validated", "normalized", "brain_extracted", "registered", "resampled", "qc", "processed"]


def organize_output_paths(job_id: str, root: str | None = None) -> dict[str, str]:
    base_root = Path(root or os.getenv("MRI_STORAGE_ROOT", "ingestion_storage")) / str(job_id)
    base_root.mkdir(parents=True, exist_ok=True)
    paths: dict[str, str] = {}
    for stage in STAGES:
        stage_dir = base_root / stage
        stage_dir.mkdir(parents=True, exist_ok=True)
        paths[stage] = str(stage_dir)
    return paths


def stage_manifest(job_id: str, root: str | None = None) -> dict[str, Any]:
    return {"job_id": job_id, "stages": organize_output_paths(job_id, root=root)}
