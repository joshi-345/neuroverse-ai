from __future__ import annotations

from pathlib import Path

from dataset_platform.mri_ad.phase5.explainability import Phase5ExplainabilityService
from dataset_platform.mri_ad.phase5.schemas import ExplainabilityReport


class Phase6PipelineService:
    """Orchestrates the Phase 6 MRI AD inference pipeline.

    This service wires the MRI segmentation step together with the explainability
    stage, producing an enhanced clinical research payload for dashboard consumption.
    """

    def __init__(self, storage_dir: str | None = None) -> None:
        self.storage_dir = Path(storage_dir or "phase6_pipeline")
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.explainability_service = Phase5ExplainabilityService(storage_dir=str(self.storage_dir / "phase5"))

    def run(self, image_path: Path, subject_id: str, session_id: str | None = None) -> ExplainabilityReport:
        return self.explainability_service.explain(image_path, subject_id=subject_id, session_id=session_id)
