"""Validation utilities for MRI AD manifests.

This module provides light validation rules for MSD hippocampus segmentation entries
and OASIS-style AD/CN classification entries. It works with file-system-backed
NIfTI assets and raises explicit validation errors when the contract is broken.
"""

from __future__ import annotations

from pathlib import Path

import nibabel as nib
import numpy as np

from dataset_platform.mri_ad.contracts import (
    HippocampusManifestEntry,
    HippocampusManifest,
    OasisClassificationEntry,
    OasisClassificationManifest,
)


class ManifestValidationError(ValueError):
    pass


def _load_nifti(path: Path) -> nib.Nifti1Image:
    try:
        return nib.load(str(path))
    except Exception as exc:
        raise ManifestValidationError(f"Unable to read NIfTI file at {path}: {exc}") from exc


def validate_hippocampus_entry(entry: HippocampusManifestEntry, root_dir: Path | None = None) -> HippocampusManifestEntry:
    image_path = Path(entry.image_path)
    label_path = Path(entry.label_path)
    if root_dir is not None:
        image_path = root_dir / image_path
        label_path = root_dir / label_path

    if not image_path.exists():
        raise ManifestValidationError(f"Image file does not exist: {image_path}")
    if not label_path.exists():
        raise ManifestValidationError(f"Label file does not exist: {label_path}")

    image = _load_nifti(image_path)
    label = _load_nifti(label_path)

    if image.shape != label.shape:
        raise ManifestValidationError(
            f"Image and label shapes do not match: {image.shape} vs {label.shape}"
        )

    label_data = np.asarray(label.dataobj, dtype=np.int32)
    unique_values = np.unique(label_data)
    if not set(unique_values).issubset({0, 1}):
        raise ManifestValidationError(
            f"Segmentation labels must be binary 0/1, found {unique_values.tolist()}"
        )

    if entry.split not in {"train", "val", "test"}:
        raise ManifestValidationError(f"Unexpected split value: {entry.split}")

    return entry


def validate_segmentation_manifest(manifest: HippocampusManifest, root_dir: Path | None = None) -> HippocampusManifest:
    for entry in manifest.entries:
        validate_hippocampus_entry(entry, root_dir=root_dir)
    return manifest


def validate_classification_entry(entry: OasisClassificationEntry, root_dir: Path | None = None) -> OasisClassificationEntry:
    image_path = Path(entry.image_path)
    if root_dir is not None:
        image_path = root_dir / image_path

    if not image_path.exists():
        raise ManifestValidationError(f"Image file does not exist: {image_path}")

    _load_nifti(image_path)

    if entry.label not in {"AD", "CN"}:
        raise ManifestValidationError(f"Classification label must be AD or CN, got {entry.label}")
    if entry.diagnosis not in {"AD", "CN"}:
        raise ManifestValidationError(f"Diagnosis must be AD or CN, got {entry.diagnosis}")
    if entry.label != entry.diagnosis:
        raise ManifestValidationError("Label and diagnosis must match")

    return entry


def validate_oasis_manifest(manifest: OasisClassificationManifest, root_dir: Path | None = None) -> OasisClassificationManifest:
    for entry in manifest.entries:
        validate_classification_entry(entry, root_dir=root_dir)
    return manifest
