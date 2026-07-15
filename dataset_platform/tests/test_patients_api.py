from __future__ import annotations

from sqlalchemy.orm import Session
from fastapi.testclient import TestClient

from dataset_platform.models.clinical import PatientDirectoryRecord, PatientSessionRecord


def test_patients_search_returns_results(test_client: TestClient, db_session: Session) -> None:
    db_session.add(
        PatientDirectoryRecord(
            external_id="ehr-1001",
            name="Ava Rodriguez",
            age=62,
            gender="Female",
            clinical_notes="Research participant with early-stage cognitive impairment.",
            medications="Donepezil 5mg QD",
            resting_hr=71,
            blood_pressure="126/80 mmHg",
            handedness="Right",
            medical_history=["Mild MCI diagnosed 2024"],
        )
    )
    db_session.commit()

    response = test_client.get("/patients?query=ava")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert any(item["name"] == "Ava Rodriguez" for item in data)


def test_sessions_history_returns_records(test_client: TestClient, db_session: Session) -> None:
    patient = PatientDirectoryRecord(
        external_id="ehr-1001",
        name="Ava Rodriguez",
        age=62,
        gender="Female",
        clinical_notes="Research participant with early-stage cognitive impairment.",
        medications="Donepezil 5mg QD",
        resting_hr=71,
        blood_pressure="126/80 mmHg",
        handedness="Right",
        medical_history=["Mild MCI diagnosed 2024"],
    )
    db_session.add(patient)
    db_session.flush()
    db_session.add(
        PatientSessionRecord(
            patient_id=patient.id,
            patient_name="Ava Rodriguez",
            started_at="2026-07-14T09:15:00Z",
            session_type="Neurodegenerative Follow-up",
            status="active",
            actor="dashboard",
        )
    )
    db_session.commit()

    response = test_client.get("/sessions?actor=dashboard")

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert any(item["name"] == "Ava Rodriguez" for item in data)
