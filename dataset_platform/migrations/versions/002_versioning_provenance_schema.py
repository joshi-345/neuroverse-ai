from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'dataset_manifests',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('version_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('relative_path', sa.String(length=500), nullable=False),
        sa.Column('file_name', sa.String(length=255), nullable=False),
        sa.Column('file_extension', sa.String(length=50), nullable=True),
        sa.Column('mime_type', sa.String(length=100), nullable=True),
        sa.Column('size_bytes', sa.Integer(), nullable=False),
        sa.Column('checksum', sa.String(length=255), nullable=True),
        sa.Column('uploaded_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('compressed', sa.Boolean(), nullable=False),
        sa.Column('validation_status', sa.String(length=50), nullable=False),
        sa.Column('operation', sa.String(length=50), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['version_id'], ['dataset_versions.id']),
    )
    op.create_table(
        'dataset_lineage',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('dataset_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('version_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('parent_version_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('relationship_type', sa.String(length=50), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['dataset_id'], ['datasets.id']),
        sa.ForeignKeyConstraint(['version_id'], ['dataset_versions.id']),
        sa.ForeignKeyConstraint(['parent_version_id'], ['dataset_versions.id']),
    )
    op.create_table(
        'dataset_provenance',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('dataset_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('version_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('source', sa.String(length=500), nullable=True),
        sa.Column('download_source', sa.String(length=500), nullable=True),
        sa.Column('license', sa.String(length=100), nullable=True),
        sa.Column('citation', sa.Text(), nullable=True),
        sa.Column('import_timestamp', sa.DateTime(timezone=True), nullable=True),
        sa.Column('validation_history', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('cleaning_pipeline', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('preprocessing_pipeline', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('feature_engineering_pipeline', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('augmentation_operations', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('label_updates', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('export_history', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('experiment_usage', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('model_usage', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['dataset_id'], ['datasets.id']),
        sa.ForeignKeyConstraint(['version_id'], ['dataset_versions.id']),
    )
    op.create_table(
        'dataset_changes',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('version_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('change_type', sa.String(length=100), nullable=False),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('details', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['version_id'], ['dataset_versions.id']),
    )
    op.create_table(
        'metadata_snapshots',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('version_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('snapshot', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['version_id'], ['dataset_versions.id']),
    )
    op.create_table(
        'version_tags',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('version_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('tag', sa.String(length=100), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['version_id'], ['dataset_versions.id']),
    )
    op.create_table(
        'version_artifacts',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('version_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('artifact_type', sa.String(length=100), nullable=False),
        sa.Column('artifact_uri', sa.String(length=500), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['version_id'], ['dataset_versions.id']),
    )
    op.add_column('dataset_versions', sa.Column('parent_version', sa.String(length=50), nullable=True))
    op.add_column('dataset_versions', sa.Column('version_name', sa.String(length=255), nullable=True))
    op.add_column('dataset_versions', sa.Column('description', sa.Text(), nullable=True))
    op.add_column('dataset_versions', sa.Column('created_by', sa.String(length=255), nullable=True))
    op.add_column('dataset_versions', sa.Column('status', sa.String(length=50), nullable=False, server_default='draft'))
    op.add_column('dataset_versions', sa.Column('storage_location', sa.String(length=500), nullable=True))
    op.add_column('dataset_versions', sa.Column('file_manifest', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('dataset_versions', sa.Column('file_count', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('dataset_versions', sa.Column('dataset_size', sa.Integer(), nullable=False, server_default='0'))
    op.add_column('dataset_versions', sa.Column('metadata_snapshot', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('dataset_versions', sa.Column('validation_report', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('dataset_versions', sa.Column('checksum', sa.String(length=255), nullable=True))
    op.add_column('dataset_versions', sa.Column('digital_fingerprint', sa.String(length=255), nullable=True))
    op.add_column('dataset_versions', sa.Column('provenance_summary', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('dataset_versions', sa.Column('lineage_summary', postgresql.JSONB(astext_type=sa.Text()), nullable=True))


def downgrade() -> None:
    op.drop_table('version_artifacts')
    op.drop_table('version_tags')
    op.drop_table('metadata_snapshots')
    op.drop_table('dataset_changes')
    op.drop_table('dataset_provenance')
    op.drop_table('dataset_lineage')
    op.drop_table('dataset_manifests')
    op.drop_column('dataset_versions', 'lineage_summary')
    op.drop_column('dataset_versions', 'provenance_summary')
    op.drop_column('dataset_versions', 'digital_fingerprint')
    op.drop_column('dataset_versions', 'checksum')
    op.drop_column('dataset_versions', 'validation_report')
    op.drop_column('dataset_versions', 'metadata_snapshot')
    op.drop_column('dataset_versions', 'dataset_size')
    op.drop_column('dataset_versions', 'file_count')
    op.drop_column('dataset_versions', 'file_manifest')
    op.drop_column('dataset_versions', 'storage_location')
    op.drop_column('dataset_versions', 'status')
    op.drop_column('dataset_versions', 'created_by')
    op.drop_column('dataset_versions', 'description')
    op.drop_column('dataset_versions', 'version_name')
    op.drop_column('dataset_versions', 'parent_version')
