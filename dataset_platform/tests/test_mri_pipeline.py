from dataset_platform.mri.profiles import load_profile
from dataset_platform.mri.qc import compute_qc_metrics
from dataset_platform.mri.validation import validate_mri_file


def test_mri_profile_loading() -> None:
    profile = load_profile("General Structural MRI")
    assert profile["reorient"] is True
    assert profile["qc"] is True


def test_mri_validation_and_qc_metrics(tmp_path) -> None:
    file_path = tmp_path / "sample.nii.gz"
    file_path.write_bytes(b"fake")

    validation = validate_mri_file(file_path)
    qc = compute_qc_metrics({"dimensions": {"x": 64, "y": 64, "z": 1}})

    assert validation["passed"] is True
    assert qc["quality_score"] > 0.5
