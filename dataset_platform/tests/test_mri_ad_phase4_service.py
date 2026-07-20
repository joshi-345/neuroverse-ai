"""Phase 4 inference service unit tests."""

from pathlib import Path
import tempfile

from dataset_platform.mri_ad.phase4.inference import Phase4InferenceService
from dataset_platform.tests.conftest import make_nifti_bytes


def test_phase4_inference_service_creates_segmentation(tmp_path: Path) -> None:
    image_bytes = make_nifti_bytes()
    image_path = tmp_path / "input.nii"
    image_path.write_bytes(image_bytes)

    storage_dir = tmp_path / "outputs"
    service = Phase4InferenceService(storage_dir=str(storage_dir))

    result = service.infer(image_path, subject_id="sub-001", session_id="ses-01")

    assert result["subject_id"] == "sub-001"
    assert result["session_id"] == "ses-01"
    assert result["modality"] == "MRI"
    assert Path(result["segmentation_path"]).exists()
    assert 0.0 <= result["quality"]["volume_fraction"] <= 1.0
    assert isinstance(result["quality"]["nonzero_voxels"], int)
