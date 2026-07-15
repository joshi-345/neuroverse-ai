"""Celery worker entry point.

Usage (Docker or CLI):
    celery -A dataset_platform.ingestion.queue.worker worker --loglevel=info -Q ingestion
"""

from dataset_platform.ingestion.queue.celery_app import celery_app  # noqa: F401
from dataset_platform.ingestion.queue import tasks  # noqa: F401
from dataset_platform.core.logging import setup_logging

setup_logging()
