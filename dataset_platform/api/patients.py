from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Query
from sqlalchemy.orm import Session

from dataset_platform.database import SessionLocal
from dataset_platform.models.clinical import AuditLog, PatientDirectoryRecord, PatientSessionRecord

router = APIRouter()


class PatientRecordService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def search(self, query: str | None) -> list[dict[str, Any]]:
        term = (query or "").strip().lower()
        query_obj = self.session.query(PatientDirectoryRecord)
        if term:
            query_obj = query_obj.filter(
                PatientDirectoryRecord.name.ilike(f"%{term}%")
                | PatientDirectoryRecord.clinical_notes.ilike(f"%{term}%")
            )
        rows = query_obj.order_by(PatientDirectoryRecord.created_at.desc()).all()
        self.session.add(AuditLog(message="patient-search", details={"query": term, "timestamp": datetime.now(timezone.utc).isoformat()}))
        self.session.commit()
        return [
            {
                "id": str(item.id),
                "name": item.name,
                "age": item.age,
                "gender": item.gender,
                "clinicalNotes": item.clinical_notes or "",
                "medications": item.medications or "",
                "restingHr": item.resting_hr,
                "bloodPressure": item.blood_pressure,
                "handedness": item.handedness,
                "medicalHistory": item.medical_history or [],
            }
            for item in rows
        ]

    def session_history(self, actor: str | None) -> list[dict[str, Any]]:
        rows = self.session.query(PatientSessionRecord).filter_by(actor=actor or None).order_by(PatientSessionRecord.created_at.desc()).all()
        if not rows:
            rows = self.session.query(PatientSessionRecord).order_by(PatientSessionRecord.created_at.desc()).all()
        self.session.add(AuditLog(message="session-history-read", details={"actor": actor or "unknown", "timestamp": datetime.now(timezone.utc).isoformat()}))
        self.session.commit()
        return [
            {
                "id": str(item.id),
                "patientId": str(item.patient_id or item.id),
                "name": item.patient_name,
                "startedAt": item.started_at,
                "type": item.session_type,
                "status": item.status,
            }
            for item in rows
        ]


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/patients")
def search_patients(query: str | None = Query(default=None)) -> list[dict[str, Any]]:
    with SessionLocal() as session:
        return PatientRecordService(session).search(query)


@router.get("/sessions")
def session_history(actor: str | None = Query(default=None)) -> list[dict[str, Any]]:
    with SessionLocal() as session:
        return PatientRecordService(session).session_history(actor)
