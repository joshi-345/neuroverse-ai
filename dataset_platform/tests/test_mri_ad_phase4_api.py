"""Phase 4 inference API smoke tests."""

from pathlib import Path

from dataset_platform.tests.conftest import make_nifti_bytes


def test_mri_ad_inference_endpoint(test_client, auth_headers) -> None:
    buf = make_nifti_bytes()
    response = test_client.post(
        "/mri/ad/infer",
        files={"file": ("test.nii", buf, "application/octet-stream")},
        data={"subject_id": "sub-001", "session_id": "ses-01"},
        headers=auth_headers,
    )

    assert response.status_code == 201
    body = response.json()
    assert body["subject_id"] == "sub-001"
    assert body["session_id"] == "ses-01"
    assert body["modality"] == "MRI"
    assert body["segmentation_path"]
    assert Path(body["segmentation_path"]).exists()
    assert isinstance(body["quality"], dict)
