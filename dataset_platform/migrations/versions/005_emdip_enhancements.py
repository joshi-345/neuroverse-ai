"""005 — EMDIP enhancements.

Adds new columns to existing ingestion tables and creates the
``ingestion_notifications`` table.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "005_emdip_enhancements"
down_revision = "004_ingestion_platform"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── ingestion_jobs: new columns ────────────────────────────────────
    op.add_column("ingestion_jobs", sa.Column("user_id", sa.String(255), nullable=True))
    op.add_column("ingestion_jobs", sa.Column("dataset_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column("ingestion_jobs", sa.Column("priority", sa.Integer(), server_default="0", nullable=False))
    op.add_column("ingestion_jobs", sa.Column("total_files", sa.Integer(), server_default="0", nullable=False))
    op.add_column("ingestion_jobs", sa.Column("processed_files", sa.Integer(), server_default="0", nullable=False))
    op.add_column("ingestion_jobs", sa.Column("total_bytes", sa.BigInteger(), server_default="0", nullable=False))
    op.add_column("ingestion_jobs", sa.Column("processed_bytes", sa.BigInteger(), server_default="0", nullable=False))
    op.add_column("ingestion_jobs", sa.Column("started_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("ingestion_jobs", sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("ingestion_jobs", sa.Column("retry_count", sa.Integer(), server_default="0", nullable=False))
    op.add_column("ingestion_jobs", sa.Column("max_retries", sa.Integer(), server_default="3", nullable=False))
    op.add_column("ingestion_jobs", sa.Column("cancellation_requested", sa.Boolean(), server_default="false", nullable=False))

    op.create_index("ix_ingestion_jobs_status", "ingestion_jobs", ["status"])
    op.create_index("ix_ingestion_jobs_user", "ingestion_jobs", ["user_id"])
    op.create_index("ix_ingestion_jobs_created", "ingestion_jobs", ["created_at"])

    # ── ingestion_files: new columns ───────────────────────────────────
    op.add_column("ingestion_files", sa.Column("detected_type", sa.String(100), nullable=True))
    op.add_column("ingestion_files", sa.Column("is_duplicate", sa.Boolean(), server_default="false", nullable=False))
    op.add_column("ingestion_files", sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True))

    # Change size_bytes to BigInteger (PostgreSQL handles this gracefully)
    op.alter_column("ingestion_files", "size_bytes", type_=sa.BigInteger(), existing_type=sa.Integer())

    op.create_index("ix_ingestion_files_job", "ingestion_files", ["job_id"])
    op.create_index("ix_ingestion_files_checksum", "ingestion_files", ["checksum"])
    op.create_index("ix_ingestion_files_type", "ingestion_files", ["file_type"])

    # ── extracted_metadata: new column ─────────────────────────────────
    op.add_column("extracted_metadata", sa.Column("extractor_name", sa.String(100), server_default="unknown"))

    # ── ingestion_validation_reports: new column ───────────────────────
    op.add_column("ingestion_validation_reports", sa.Column("checks", postgresql.JSONB(astext_type=sa.Text()), nullable=True))

    # ── duplicate_reports: new columns ─────────────────────────────────
    op.add_column("duplicate_reports", sa.Column("is_duplicate", sa.Boolean(), server_default="false", nullable=False))
    op.add_column("duplicate_reports", sa.Column("match_level", sa.String(50), server_default="'none'"))

    # ── storage_locations: new columns ─────────────────────────────────
    op.add_column("storage_locations", sa.Column("bucket", sa.String(255), server_default="'neuroverse-datasets'"))
    op.add_column("storage_locations", sa.Column("checksum", sa.String(255), nullable=True))
    op.add_column("storage_locations", sa.Column("size_bytes", sa.BigInteger(), server_default="0", nullable=False))

    # ── provenance_records: new columns ────────────────────────────────
    op.add_column("provenance_records", sa.Column("action", sa.String(100), server_default="'imported'"))
    op.add_column("provenance_records", sa.Column("actor", sa.String(255), server_default="'system'"))
    op.add_column("provenance_records", sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True))

    # ── ingestion_logs: indexes ────────────────────────────────────────
    op.create_index("ix_ingestion_logs_job", "ingestion_logs", ["job_id"])
    op.create_index("ix_ingestion_logs_level", "ingestion_logs", ["level"])

    # ── ingestion_notifications (new table) ────────────────────────────
    op.create_table(
        "ingestion_notifications",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("job_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("event", sa.String(100), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("delivered", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["job_id"], ["ingestion_jobs.id"]),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ingestion_notifications_job", "ingestion_notifications", ["job_id"])


def downgrade() -> None:
    op.drop_table("ingestion_notifications")

    op.drop_index("ix_ingestion_logs_level")
    op.drop_index("ix_ingestion_logs_job")

    op.drop_column("provenance_records", "updated_at")
    op.drop_column("provenance_records", "actor")
    op.drop_column("provenance_records", "action")

    op.drop_column("storage_locations", "size_bytes")
    op.drop_column("storage_locations", "checksum")
    op.drop_column("storage_locations", "bucket")

    op.drop_column("duplicate_reports", "match_level")
    op.drop_column("duplicate_reports", "is_duplicate")

    op.drop_column("ingestion_validation_reports", "checks")
    op.drop_column("extracted_metadata", "extractor_name")

    op.drop_index("ix_ingestion_files_type")
    op.drop_index("ix_ingestion_files_checksum")
    op.drop_index("ix_ingestion_files_job")
    op.alter_column("ingestion_files", "size_bytes", type_=sa.Integer(), existing_type=sa.BigInteger())
    op.drop_column("ingestion_files", "updated_at")
    op.drop_column("ingestion_files", "is_duplicate")
    op.drop_column("ingestion_files", "detected_type")

    op.drop_index("ix_ingestion_jobs_created")
    op.drop_index("ix_ingestion_jobs_user")
    op.drop_index("ix_ingestion_jobs_status")
    op.drop_column("ingestion_jobs", "cancellation_requested")
    op.drop_column("ingestion_jobs", "max_retries")
    op.drop_column("ingestion_jobs", "retry_count")
    op.drop_column("ingestion_jobs", "completed_at")
    op.drop_column("ingestion_jobs", "started_at")
    op.drop_column("ingestion_jobs", "processed_bytes")
    op.drop_column("ingestion_jobs", "total_bytes")
    op.drop_column("ingestion_jobs", "processed_files")
    op.drop_column("ingestion_jobs", "total_files")
    op.drop_column("ingestion_jobs", "priority")
    op.drop_column("ingestion_jobs", "dataset_id")
    op.drop_column("ingestion_jobs", "user_id")
