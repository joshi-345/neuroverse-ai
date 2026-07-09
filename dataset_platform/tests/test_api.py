from fastapi.testclient import TestClient

from dataset_platform.main import app

client = TestClient(app)


def test_health_endpoint() -> None:
    response = client.get("/health")
    assert response.status_code == 200


def test_list_datasets_empty() -> None:
    response = client.get("/datasets")
    assert response.status_code == 200


def test_list_licenses() -> None:
    response = client.get("/licenses")
    assert response.status_code == 200
    data = response.json()
    assert "licenses" in data


def test_metadata_endpoint() -> None:
    response = client.get("/metadata")
    assert response.status_code == 200


def test_dataset_versioning_flow() -> None:
    create_response = client.post(
        "/datasets",
        json={
            "name": "Demo MRI Dataset",
            "description": "Neuro imaging sample",
            "dataset_type": "imaging",
            "modality": "MRI",
            "license": "CC-BY-4.0",
            "version": "1.0.0",
        },
    )
    assert create_response.status_code == 201
    dataset = create_response.json()

    versions_response = client.get(f"/datasets/{dataset['id']}/versions")
    assert versions_response.status_code == 200
    assert versions_response.json() == []

    version_response = client.post(
        f"/datasets/{dataset['id']}/versions",
        json={
            "version": "1.1.0",
            "version_name": "Initial release",
            "description": "First curated release",
            "release_notes": "Initial provenance-enabled release",
            "parent_version": "1.0.0",
            "metadata_snapshot": {"modality": "MRI", "subject_count": 12},
        },
    )
    assert version_response.status_code == 201
    created_version = version_response.json()
    assert created_version["version"] == "1.1.0"

    lineage_response = client.get(f"/datasets/{dataset['id']}/lineage")
    assert lineage_response.status_code == 200
    assert lineage_response.json()["dataset_id"] == dataset["id"]

    provenance_response = client.get(f"/datasets/{dataset['id']}/provenance")
    assert provenance_response.status_code == 200
    assert provenance_response.json()["dataset_id"] == dataset["id"]

    manifest_response = client.get(f"/versions/{created_version['id']}/manifest")
    assert manifest_response.status_code == 200
    assert manifest_response.json()["files"] == []

    compare_response = client.get(f"/versions/{created_version['id']}/compare/{created_version['id']}")
    assert compare_response.status_code == 200
    assert compare_response.json()["comparison"]["status"] == "identical"
