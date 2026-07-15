from __future__ import annotations

from fastapi.testclient import TestClient


def test_patient_state_round_trip_and_audit_log(test_client: TestClient) -> None:
    consent_response = test_client.post(
        "/patient-state/consent",
        json={"accepted": True, "actor": "tester"},
    )
    assert consent_response.status_code == 200
    assert consent_response.json()["accepted"] is True

    save_response = test_client.put(
        "/patient-state",
        json={
            "actor": "tester",
            "kind": "autosave",
            "payload": {
                "patient": {"id": "P-1", "name": "Test Patient"},
                "activeTab": "mri",
                "timestamp": "2026-07-15T00:00:00Z",
            },
        },
    )
    assert save_response.status_code == 200
    body = save_response.json()
    assert body["kind"] == "autosave"
    assert body["payload"]["patient"]["name"] == "Test Patient"

    load_response = test_client.get("/patient-state?kind=autosave&actor=tester")
    assert load_response.status_code == 200
    assert load_response.json()["payload"]["activeTab"] == "mri"

    audit_response = test_client.get("/patient-state/audit")
    assert audit_response.status_code == 200
    audit_entries = audit_response.json()
    assert any(entry["action"] == "write" for entry in audit_entries)
    assert any(entry["action"] == "read" for entry in audit_entries)
