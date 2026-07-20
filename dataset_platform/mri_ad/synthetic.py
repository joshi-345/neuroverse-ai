"""Synthetic hippocampus segmentation and AD classification data generator.

This module produces NIfTI datasets that mirror the storage and manifest layout of
MSD Task04_Hippocampus and a simplified OASIS AD/CN cross-sectional classification
set, enabling deterministic tests without real downloaded data.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import nibabel as nib
import numpy as np

from dataset_platform.mri_ad.contracts import (
    HippocampusManifest,
    HippocampusManifestEntry,
    OasisClassificationManifest,
    OasisClassificationEntry,
)


def _ellipsoid_mask(shape: tuple[int, int, int], center: tuple[float, float, float], radii: tuple[float, float, float]) -> np.ndarray:
    dz, dy, dx = np.ogrid[0:shape[0], 0:shape[1], 0:shape[2]]
    zc, yc, xc = center
    rz, ry, rx = radii
    mask = ((dz - zc) / rz) ** 2 + ((dy - yc) / ry) ** 2 + ((dx - xc) / rx) ** 2 <= 1.0
    return mask.astype(np.uint8)


def _create_synthetic_mri_image(
    shape: tuple[int, int, int],
    hippocampus_mask: np.ndarray,
    base_intensity: float = 80.0,
    hippocampus_intensity: float = 140.0,
    noise_std: float = 6.0,
) -> np.ndarray:
    brain_radius = min(shape) * 0.45
    center = tuple((np.array(shape) - 1) / 2.0)
    dz, dy, dx = np.ogrid[0:shape[0], 0:shape[1], 0:shape[2]]
    sphere = ((dz - center[0]) ** 2 + (dy - center[1]) ** 2 + (dx - center[2]) ** 2) <= brain_radius**2
    image = np.zeros(shape, dtype=np.float32)
    image[sphere] = base_intensity
    image[hippocampus_mask.astype(bool)] = hippocampus_intensity
    image += np.random.default_rng(42).normal(0.0, noise_std, shape).astype(np.float32)
    image = np.clip(image, 0.0, 255.0)
    return image


def _write_nifti(array: np.ndarray, path: Path) -> None:
    affine = np.eye(4, dtype=np.float32)
    image = nib.Nifti1Image(array.astype(np.float32), affine)
    path.parent.mkdir(parents=True, exist_ok=True)
    nib.save(image, str(path))


def generate_synthetic_hippocampus_manifest(
    output_dir: Path,
    subject_count: int = 6,
    splits: dict[str, int] | None = None,
    shape: tuple[int, int, int] = (64, 64, 64),
    seed: int = 1234,
) -> HippocampusManifest:
    rng = np.random.default_rng(seed)
    splits = splits or {"train": subject_count - 2, "val": 1, "test": 1}
    assert sum(splits.values()) == subject_count, "splits must sum to subject_count"

    images_dir = output_dir / "Task04_Hippocampus" / "imagesTr"
    labels_dir = output_dir / "Task04_Hippocampus" / "labelsTr"
    entries: list[HippocampusManifestEntry] = []

    split_names = [*(["train"] * splits["train"]), *(["val"] * splits["val"]), *(["test"] * splits["test"])]
    rng.shuffle(split_names)

    for index, split_name in enumerate(split_names, start=1):
        subject_id = f"sub-{index:03d}"
        atrophy = split_name != "train" and (index % 2 == 0)
        center = (shape[0] * 0.47, shape[1] * 0.52, shape[2] * 0.56)
        radii = (shape[0] * 0.08, shape[1] * 0.14, shape[2] * (0.08 if not atrophy else 0.06))
        mask = _ellipsoid_mask(shape, center, radii)
        if atrophy:
            mask = mask & (_ellipsoid_mask(shape, center, (radii[0] * 0.85, radii[1] * 0.85, radii[2] * 0.85)))

        image = _create_synthetic_mri_image(shape, mask)
        image_file = images_dir / f"{subject_id}_T1w.nii.gz"
        label_file = labels_dir / f"{subject_id}_label.nii.gz"
        _write_nifti(image, image_file)
        _write_nifti(mask, label_file)

        entries.append(
            HippocampusManifestEntry(
                subject_id=subject_id,
                image_path=str(image_file.relative_to(output_dir)),
                label_path=str(label_file.relative_to(output_dir)),
                split=split_name,
                site="synthetic",
                metadata={"atrophy": bool(atrophy), "shape": list(shape)},
            )
        )

    manifest = HippocampusManifest(entries=entries)
    return manifest


def generate_synthetic_oasis_manifest(
    output_dir: Path,
    subject_count: int = 8,
    ad_ratio: float = 0.5,
    shape: tuple[int, int, int] = (80, 96, 80),
    seed: int = 4242,
) -> OasisClassificationManifest:
    rng = np.random.default_rng(seed)
    images_dir = output_dir / "OASIS_AD_CN" / "images"
    entries: list[OasisClassificationEntry] = []

    num_ad = int(round(subject_count * ad_ratio))
    num_cn = subject_count - num_ad
    labels = ["AD"] * num_ad + ["CN"] * num_cn
    rng.shuffle(labels)

    for index, label in enumerate(labels, start=1):
        subject_id = f"oasis-{index:03d}"
        cdr = 0.0 if label == "CN" else float(rng.choice([0.5, 1.0, 1.5]))
        age = int(rng.integers(60, 90) if label == "AD" else rng.integers(50, 80))
        gender = rng.choice(["M", "F"])
        atrophy_scale = 0.55 if label == "AD" else 0.75

        center = (shape[0] * 0.48, shape[1] * 0.49, shape[2] * 0.52)
        radii = (shape[0] * atrophy_scale * 0.08, shape[1] * atrophy_scale * 0.12, shape[2] * 0.08)
        mask = _ellipsoid_mask(shape, center, radii)
        image = _create_synthetic_mri_image(shape, mask, hippocampus_intensity=150.0 if label == "CN" else 130.0)
        image_file = images_dir / f"{subject_id}_T1w.nii.gz"
        _write_nifti(image, image_file)

        entries.append(
            OasisClassificationEntry(
                subject_id=subject_id,
                image_path=str(image_file.relative_to(output_dir)),
                label=label,
                diagnosis=label,
                cdr=cdr,
                age=age,
                gender=gender,
                metadata={"synthetic_atrophy": label == "AD"},
            )
        )

    manifest = OasisClassificationManifest(entries=entries)
    return manifest
