"""Phase 6 MRI AD integration smoke tests."""

from pathlib import Path

from dataset_platform.tests.conftest import make_nifti_bytes


def test_mri_ad_pipeline_endpoint(test_client, auth_headers) -> None:
    buf = make_nifti_bytes()
    response = test_client.post(
        "/mri/ad/pipeline",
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
    assert body["overlay_image_path"]
    assert Path(body["overlay_image_path"]).exists()
    assert body["overlay_image_data"].startswith("data:image/png;base64,")
    assert isinstance(body["feature_importance"], list)
    assert isinstance(body["region_metrics"], list)
    assert body["disclaimer"] == "Research prototype output — not a clinical diagnosis. For decision support and research purposes only."
