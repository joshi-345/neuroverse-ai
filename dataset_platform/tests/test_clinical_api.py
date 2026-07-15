from fastapi.testclient import TestClient

from dataset_platform.main import app

client = TestClient(app)


def test_clinical_import_clean_encode_scale_and_validate_flow() -> None:
    csv_content = "age,sex,score,diagnosis\n65,M,10,control\n70,F,12,case\n"
    import_response = client.post(
        "/clinical/import",
        files={"file": ("clinical.csv", csv_content.encode("utf-8"), "text/csv")},
        data={"dataset_name": "demo-study", "source": "unit-test"},
    )
    assert import_response.status_code == 201
    import_payload = import_response.json()
    assert import_payload["job_id"]
    assert import_payload["status"] in {"queued", "completed"}

    clean_response = client.post(
        "/clinical/clean",
        json={"job_id": import_payload["job_id"], "drop_duplicates": True, "fill_missing": "median"},
    )
    assert clean_response.status_code == 200
    assert clean_response.json()["status"] == "completed"

    encode_response = client.post(
        "/clinical/encode",
        json={"job_id": import_payload["job_id"], "method": "one-hot"},
    )
    assert encode_response.status_code == 200
    assert encode_response.json()["status"] == "completed"

    scale_response = client.post(
        "/clinical/scale",
        json={"job_id": import_payload["job_id"], "method": "standard"},
    )
    assert scale_response.status_code == 200
    assert scale_response.json()["status"] == "completed"

    validate_response = client.post(
        "/clinical/validate",
        json={"job_id": import_payload["job_id"]},
    )
    assert validate_response.status_code == 200
    assert validate_response.json()["status"] == "completed"

    jobs_response = client.get("/clinical/jobs")
    assert jobs_response.status_code == 200
    assert len(jobs_response.json()) >= 1

    metadata_response = client.get(f"/clinical/metadata/{import_payload['job_id']}")
    assert metadata_response.status_code == 200
    assert metadata_response.json()["dataset_id"]

    qc_response = client.get(f"/clinical/qc/{import_payload['job_id']}")
    assert qc_response.status_code == 200
    assert "completeness" in qc_response.json()
