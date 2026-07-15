from __future__ import annotations

import base64
import json
import os
import uuid
from datetime import datetime, timezone
from typing import Any

from cryptography.fernet import Fernet
from fastapi import APIRouter, HTTPException, Query
from sqlalchemy.orm import Session

from dataset_platform.database import SessionLocal
from dataset_platform.models.clinical import AuditLog, PatientStateRecord

router = APIRouter()


class PatientStateService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.key = os.getenv("PATIENT_STATE_ENCRYPTION_KEY") or os.getenv("DATASET_PLATFORM_ENCRYPTION_KEY")
        if not self.key:
            self.key = Fernet.generate_key().decode("utf-8")
            os.environ["PATIENT_STATE_ENCRYPTION_KEY"] = self.key
        self.cipher = Fernet(self.key.encode("utf-8"))
        self.retention_days = int(os.getenv("PATIENT_STATE_RETENTION_DAYS", "90"))

    def _record_audit(self, action: str, actor: str, resource: str, details: dict[str, Any] | None = None) -> None:
        self.session.add(
            AuditLog(
                message=f"patient-state:{action}",
                details={
                    "actor": actor,
                    "resource": resource,
                    "action": action,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    **(details or {}),
                },
            )
        )
        self.session.commit()

    def _encrypt_payload(self, payload: dict[str, Any]) -> str:
        plain = json.dumps(payload, sort_keys=True).encode("utf-8")
        return self.cipher.encrypt(plain).decode("utf-8")

    def _decrypt_payload(self, cipher_text: str) -> dict[str, Any]:
        try:
            plain = self.cipher.decrypt(cipher_text.encode("utf-8"))
        except Exception as exc:  # pragma: no cover - defensive
            raise HTTPException(status_code=400, detail="Unable to decrypt patient state") from exc
        return json.loads(plain.decode("utf-8"))

    def save(self, actor: str, kind: str, payload: dict[str, Any]) -> dict[str, Any]:
        encrypted = self._encrypt_payload(payload)
        created_at = datetime.now(timezone.utc)
        existing = self.session.query(PatientStateRecord).filter_by(actor=actor, kind=kind).order_by(PatientStateRecord.updated_at.desc()).first()
        if existing is None:
            record = PatientStateRecord(actor=actor, kind=kind, cipher_text=encrypted, metadata={"kind": kind}, created_at=created_at, updated_at=created_at)
            self.session.add(record)
        else:
            existing.cipher_text = encrypted
            existing.updated_at = created_at
            existing.record_metadata = {"kind": kind}
            record = existing
        self.session.commit()
        self._record_audit("write", actor, f"patient-state:{kind}", {"kind": kind})
        return {
            "id": str(record.id),
            "kind": kind,
            "payload": payload,
            "created_at": record.created_at.isoformat() if record.created_at else created_at.isoformat(),
            "updated_at": record.updated_at.isoformat() if record.updated_at else created_at.isoformat(),
        }

    def load(self, actor: str, kind: str) -> dict[str, Any]:
        record = self.session.query(PatientStateRecord).filter_by(actor=actor, kind=kind).order_by(PatientStateRecord.updated_at.desc()).first()
        self._record_audit("read", actor, f"patient-state:{kind}", {"kind": kind})
        if record is None:
            raise HTTPException(status_code=404, detail="No patient state found")
        payload = self._decrypt_payload(record.cipher_text)
        return {
            "id": str(record.id),
            "kind": kind,
            "payload": payload,
            "created_at": record.created_at.isoformat() if record.created_at else None,
            "updated_at": record.updated_at.isoformat() if record.updated_at else None,
        }

    def consent(self, actor: str, accepted: bool, rationale: str | None = None) -> dict[str, Any]:
        self._record_audit("consent", actor, "patient-state:consent", {"accepted": accepted, "rationale": rationale})
        return {
            "accepted": accepted,
            "actor": actor,
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        }

    def audit_log(self) -> list[dict[str, Any]]:
        rows = self.session.query(AuditLog).filter(AuditLog.message.like("patient-state:%")).order_by(AuditLog.created_at.desc()).all()
        return [
            {
                "id": str(item.id),
                "action": item.message.split(":", 1)[1],
                "actor": (item.details or {}).get("actor", "system"),
                "resource": (item.details or {}).get("resource", "patient-state"),
                "created_at": item.created_at.isoformat() if item.created_at else None,
            }
            for item in rows
        ]


def get_db() -> Session:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/consent")
def consent(payload: dict[str, Any]) -> dict[str, Any]:
    actor = str(payload.get("actor", "unknown"))
    accepted = bool(payload.get("accepted", False))
    rationale = payload.get("rationale")
    with SessionLocal() as session:
        service = PatientStateService(session)
        return service.consent(actor=actor, accepted=accepted, rationale=rationale)


@router.put("")
def save_state(payload: dict[str, Any]) -> dict[str, Any]:
    actor = str(payload.get("actor", "unknown"))
    kind = str(payload.get("kind", "autosave"))
    data = payload.get("payload") or {}
    if not isinstance(data, dict):
        raise HTTPException(status_code=400, detail="payload must be an object")
    with SessionLocal() as session:
        service = PatientStateService(session)
        return service.save(actor=actor, kind=kind, payload=data)


@router.get("")
def load_state(kind: str = Query(default="autosave"), actor: str = Query(default="unknown")) -> dict[str, Any]:
    with SessionLocal() as session:
        service = PatientStateService(session)
        return service.load(actor=actor, kind=kind)


@router.get("/audit")
def audit_log() -> list[dict[str, Any]]:
    with SessionLocal() as session:
        service = PatientStateService(session)
        return service.audit_log()
