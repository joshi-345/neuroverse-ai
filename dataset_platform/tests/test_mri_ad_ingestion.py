"""Tests for the NeuroVerse MRI AD manifest contracts and synthetic generators."""

from pathlib import Path

from dataset_platform.mri_ad import (
    generate_synthetic_hippocampus_manifest,
    generate_synthetic_oasis_manifest,
    validate_oasis_manifest,
    validate_segmentation_manifest,
)


def test_generate_and_validate_synthetic_hippocampus_manifest(tmp_path: Path) -> None:
    output_dir = tmp_path / "synthetic_msd"
    manifest = generate_synthetic_hippocampus_manifest(output_dir, subject_count=5, splits={"train": 3, "val": 1, "test": 1})

    assert len(manifest.entries) == 5
    assert manifest.dataset_name == "MSD Task04 Hippocampus"
    assert manifest.version == "1.0.0"

    for entry in manifest.entries:
        assert entry.split in {"train", "val", "test"}
        validate_segmentation_manifest(manifest, root_dir=output_dir)


def test_generate_and_validate_synthetic_oasis_manifest(tmp_path: Path) -> None:
    output_dir = tmp_path / "synthetic_oasis"
    manifest = generate_synthetic_oasis_manifest(output_dir, subject_count=6, ad_ratio=0.5)

    assert len(manifest.entries) == 6
    assert manifest.dataset_name == "OASIS AD vs CN"
    assert manifest.version == "1.0.0"

    validate_oasis_manifest(manifest, root_dir=output_dir)

    ad_count = sum(entry.label == "AD" for entry in manifest.entries)
    cn_count = sum(entry.label == "CN" for entry in manifest.entries)
    assert ad_count + cn_count == 6
    assert ad_count >= 1
    assert cn_count >= 1
