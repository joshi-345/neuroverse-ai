"""Model registry — imports every ORM model so that Alembic's
``target_metadata`` sees the full schema.
"""

from dataset_platform.models.dataset import (  # noqa: F401
    Dataset,
    DatasetChange,
    DatasetFile,
    DatasetLineage,
    DatasetManifestEntry,
    DatasetMetadata,
    DatasetProvenance,
    DatasetVersion,
    MetadataSnapshot,
    ValidationReport,
    VersionArtifact,
    VersionTag,
)
from dataset_platform.models.ingestion import (  # noqa: F401
    DuplicateReport,
    ExtractedMetadata,
    IngestionFile,
    IngestionJob,
    IngestionLog,
    IngestionNotification,
    IngestionValidationReport,
    ProvenanceRecord,
    StorageLocation,
)
from dataset_platform.models.clinical import (  # noqa: F401
    AuditLog,
    ClinicalDataset,
    ClinicalValidationReport,
    EncodingConfig,
    PreprocessingJob,
    PreprocessingStep,
    QualityReport,
    ScalingConfig,
)
from dataset_platform.models.storage import StorageObject  # noqa: F401
