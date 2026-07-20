"""NeuroVerse Alzheimer's MRI dataset contracts and synthetic generators.

This package defines the manifest schemas and synthetic data generation used for
hippocampus segmentation (MSD Task04_Hippocampus) and Alzheimer's vs. Cognitively
Normal classification (OASIS-style) in the NeuroVerse dataset platform.
"""

from .contracts import HippocampusManifestEntry, OasisClassificationEntry
from .synthetic import (
    generate_synthetic_hippocampus_manifest,
    generate_synthetic_oasis_manifest,
)
from .validators import (
    validate_classification_entry,
    validate_hippocampus_entry,
    validate_oasis_manifest,
    validate_segmentation_manifest,
)

__all__ = [
    "HippocampusManifestEntry",
    "OasisClassificationEntry",
    "generate_synthetic_hippocampus_manifest",
    "generate_synthetic_oasis_manifest",
    "validate_hippocampus_entry",
    "validate_classification_entry",
    "validate_segmentation_manifest",
    "validate_oasis_manifest",
]
