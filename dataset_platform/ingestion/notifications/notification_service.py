"""Notification service for ingestion job events.

Records events in the ``ingestion_notifications`` table and provides
a webhook interface for future UI integration.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from dataset_platform.core.logging import get_logger
from dataset_platform.models.ingestion import IngestionNotification, NotificationEvent

logger = get_logger("notifications")


class NotificationService:
    """Creates and manages ingestion notifications."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self._webhook_urls: list[str] = []

    def register_webhook(self, url: str) -> None:
        """Register a webhook URL for event delivery."""
        self._webhook_urls.append(url)

    # ── Event emitters ─────────────────────────────────────────────────

    def notify_upload_started(self, job_id: UUID, details: dict[str, Any] | None = None) -> IngestionNotification:
        return self._emit(job_id, NotificationEvent.UPLOAD_STARTED, "Upload started", details)

    def notify_validation_complete(self, job_id: UUID, passed: bool, details: dict[str, Any] | None = None) -> IngestionNotification:
        status = "passed" if passed else "failed"
        return self._emit(job_id, NotificationEvent.VALIDATION_COMPLETE, f"Validation {status}", details)

    def notify_dataset_registered(self, job_id: UUID, dataset_id: UUID, details: dict[str, Any] | None = None) -> IngestionNotification:
        payload = {"dataset_id": str(dataset_id), **(details or {})}
        return self._emit(job_id, NotificationEvent.DATASET_REGISTERED, "Dataset registered", payload)

    def notify_error(self, job_id: UUID, error: str, details: dict[str, Any] | None = None) -> IngestionNotification:
        payload = {"error": error, **(details or {})}
        return self._emit(job_id, NotificationEvent.ERROR_OCCURRED, f"Error: {error[:200]}", payload)

    def notify_processing_finished(self, job_id: UUID, details: dict[str, Any] | None = None) -> IngestionNotification:
        return self._emit(job_id, NotificationEvent.PROCESSING_FINISHED, "Processing finished", details)

    def notify_cancelled(self, job_id: UUID, details: dict[str, Any] | None = None) -> IngestionNotification:
        return self._emit(job_id, NotificationEvent.JOB_CANCELLED, "Job cancelled", details)

    # ── Query ──────────────────────────────────────────────────────────

    def list_notifications(self, job_id: UUID) -> list[IngestionNotification]:
        from sqlalchemy import select
        return list(
            self.session.scalars(
                select(IngestionNotification)
                .where(IngestionNotification.job_id == job_id)
                .order_by(IngestionNotification.created_at)
            ).all()
        )

    # ── Internal ───────────────────────────────────────────────────────

    def _emit(
        self,
        job_id: UUID,
        event: NotificationEvent,
        message: str,
        payload: dict[str, Any] | None = None,
    ) -> IngestionNotification:
        notification = IngestionNotification(
            job_id=job_id,
            event=event.value,
            message=message,
            payload=payload or {},
            delivered=False,
        )
        self.session.add(notification)
        self.session.flush()

        # ``event`` is structlog's positional event name; using it again as a
        # keyword raises at runtime and prevented the whole pipeline from
        # starting. Keep the domain event under an unambiguous field name.
        logger.info(
            "notification_emitted",
            job_id=str(job_id),
            notification_event=event.value,
            message=message,
        )

        # Fire webhooks (best-effort, non-blocking)
        self._fire_webhooks(job_id, event, message, payload)

        return notification

    def _fire_webhooks(
        self,
        job_id: UUID,
        event: NotificationEvent,
        message: str,
        payload: dict[str, Any] | None,
    ) -> None:
        """POST to registered webhook URLs (fire-and-forget)."""
        if not self._webhook_urls:
            return

        import json
        import urllib.request

        body = json.dumps({
            "job_id": str(job_id),
            "event": event.value,
            "message": message,
            "payload": payload or {},
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }).encode("utf-8")

        for url in self._webhook_urls:
            try:
                req = urllib.request.Request(
                    url,
                    data=body,
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                urllib.request.urlopen(req, timeout=5)
            except Exception as exc:
                logger.warning("webhook_failed", url=url, error=str(exc))
