import struct


def _make_nifti_bytes() -> bytes:
    header = bytearray(348)
    struct.pack_into("<i", header, 0, 348)
    struct.pack_into("<h", header, 40, 3)
    struct.pack_into("<h", header, 42, 64)
    struct.pack_into("<h", header, 44, 64)
    struct.pack_into("<h", header, 46, 32)
    struct.pack_into("<h", header, 70, 16)
    header[344:348] = b"n+1\x00"
    return bytes(header) + b"\x00" * 16


def test_mri_preprocess_creates_job_and_metadata(test_client, auth_headers) -> None:
    response = test_client.post(
        "/mri/preprocess",
        files={"file": ("sample.nii.gz", _make_nifti_bytes(), "application/x-gzip")},
        data={"subject_id": "sub-001", "session_id": "ses-001", "profile": "General Structural MRI"},
        headers=auth_headers,
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["job_id"]
    assert payload["status"] in {"processing", "completed"}

    metadata_response = test_client.get(f"/mri/metadata/{payload['job_id']}", headers=auth_headers)
    assert metadata_response.status_code == 200
    metadata_payload = metadata_response.json()
    assert metadata_payload["subject_id"] == "sub-001"
    assert metadata_payload["dimensions"]


def test_mri_batch_preprocess_accepts_multiple_files(test_client, auth_headers) -> None:
    response = test_client.post(
        "/mri/batch",
        files=[
            ("files", ("a.nii.gz", _make_nifti_bytes(), "application/x-gzip")),
            ("files", ("b.nii.gz", _make_nifti_bytes(), "application/x-gzip")),
        ],
        data={"profile": "General Structural MRI"},
        headers=auth_headers,
    )

    assert response.status_code == 201
    payload = response.json()
    assert len(payload["job_ids"]) == 2
