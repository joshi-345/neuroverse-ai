"""Phase 6 MRI AD pipeline service unit tests."""

from pathlib import Path

from dataset_platform.mri_ad.phase6.pipeline import Phase6PipelineService
from dataset_platform.tests.conftest import make_nifti_bytes


def test_phase6_pipeline_service_runs_end_to_end(tmp_path: Path) -> None:
    image_bytes = make_nifti_bytes()
    image_path = tmp_path / "input.nii"
    image_path.write_bytes(image_bytes)

    service = Phase6PipelineService(storage_dir=str(tmp_path / "phase6"))
    report = service.run(image_path, subject_id="sub-001", session_id="ses-01")

    assert report.subject_id == "sub-001"
    assert report.session_id == "ses-01"
    assert report.modality == "MRI"
    assert Path(report.segmentation_path).exists()
    assert Path(report.overlay_image_path).exists()
    assert report.overlay_image_data.startswith("data:image/png;base64,")
    assert report.confidence >= 0.0
    assert len(report.feature_importance) >= 1
    assert len(report.region_metrics) >= 1
    assert report.disclaimer
