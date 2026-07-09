from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '003'
down_revision = '002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'storage_objects',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('dataset_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('version_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('modality', sa.String(length=100), nullable=False),
        sa.Column('layer', sa.String(length=100), nullable=False),
        sa.Column('file_type', sa.String(length=100), nullable=False),
        sa.Column('disease_category', sa.String(length=255), nullable=True),
        sa.Column('license', sa.String(length=255), nullable=True),
        sa.Column('source', sa.String(length=500), nullable=True),
        sa.Column('citation', sa.Text(), nullable=True),
        sa.Column('checksum', sa.String(length=255), nullable=True),
        sa.Column('size_bytes', sa.Integer(), nullable=False),
        sa.Column('mime_type', sa.String(length=100), nullable=True),
        sa.Column('storage_path', sa.String(length=500), nullable=False),
        sa.Column('validation_status', sa.String(length=50), nullable=False),
        sa.Column('metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_storage_objects_dataset_id'), 'storage_objects', ['dataset_id'], unique=False)
    op.create_index(op.f('ix_storage_objects_version_id'), 'storage_objects', ['version_id'], unique=False)
    op.create_index(op.f('ix_storage_objects_modality'), 'storage_objects', ['modality'], unique=False)
    op.create_index(op.f('ix_storage_objects_layer'), 'storage_objects', ['layer'], unique=False)
    op.create_index(op.f('ix_storage_objects_validation_status'), 'storage_objects', ['validation_status'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_storage_objects_validation_status'), table_name='storage_objects')
    op.drop_index(op.f('ix_storage_objects_layer'), table_name='storage_objects')
    op.drop_index(op.f('ix_storage_objects_modality'), table_name='storage_objects')
    op.drop_index(op.f('ix_storage_objects_version_id'), table_name='storage_objects')
    op.drop_index(op.f('ix_storage_objects_dataset_id'), table_name='storage_objects')
    op.drop_table('storage_objects')
