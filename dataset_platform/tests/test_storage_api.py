from fastapi.testclient import TestClient

from dataset_platform.main import app

client = TestClient(app)


def test_storage_upload_and_retrieval_flow() -> None:
    response = client.post(
        "/storage/upload",
        files={"file": ("sample.nii.gz", b"nii-data", "application/gzip")},
        data={
            "dataset_id": "11111111-1111-1111-1111-111111111111",
            "version_id": "22222222-2222-2222-2222-222222222222",
            "modality": "MRI",
            "layer": "raw",
            "file_type": "nifti",
            "disease_category": "alzheimer",
            "license": "CC-BY-4.0",
            "source": "public-repository",
            "citation": "Sample citation",
        },
    )
    assert response.status_code == 201
    payload = response.json()
    assert payload["modality"] == "MRI"
    assert payload["storage_path"].endswith("sample.nii.gz")

    object_id = payload["id"]
    validation_response = client.post(f"/storage/objects/{object_id}/validate")
    assert validation_response.status_code == 200
    assert validation_response.json()["validation_status"] == "validated"

    search_response = client.get("/storage/objects?modality=MRI")
    assert search_response.status_code == 200
    assert len(search_response.json()["items"]) >= 1

    download_response = client.get(f"/storage/objects/{object_id}/download")
    assert download_response.status_code == 200
    assert download_response.content == b"nii-data"

    structure_response = client.get("/storage/structure")
    assert structure_response.status_code == 200
    assert "raw" in structure_response.json()["directories"]
