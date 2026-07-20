"""Deterministic MRI preprocessing pipeline for Alzheimer's AD detection.

This module provides an end-to-end preprocessing pipeline for T1-weighted MRI
volumes, including NIfTI standardization, skull stripping, bias correction,
denosing, registration, resampling, intensity normalization, ROI cropping, and
basic QC metrics.

The pipeline is intentionally deterministic and seeded so synthetic-data tests
can reproduce the same outputs on every run.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import nibabel as nib
import numpy as np
import skimage.filters
import skimage.morphology
import skimage.measure
import SimpleITK as sitk
from monai.transforms import Compose, LoadImaged, EnsureChannelFirstD, EnsureTyped, Orientationd, Spacingd, ScaleIntensityRanged, Lambdad
from pydicom import dcmread

logger = logging.getLogger(__name__)


@dataclass
class PreprocessingResult:
    standardized_path: Path
    brain_mask_path: Path
    skull_stripped_path: Path
    bias_corrected_path: Path
    denoised_path: Path
    registered_path: Path
    resampled_path: Path
    normalized_path: Path
    hippocampus_patch_path: Path
    whole_brain_crop_path: Path
    qc_metrics: dict[str, Any]


def _save_nifti(volume: np.ndarray, affine: np.ndarray, target_path: Path) -> None:
    target_path.parent.mkdir(parents=True, exist_ok=True)
    nib.save(nib.Nifti1Image(volume.astype(np.float32), affine), str(target_path))


def _load_nifti(path: Path) -> tuple[np.ndarray, np.ndarray]:
    img = nib.load(str(path))
    data = np.asarray(img.get_fdata(dtype=np.float32), dtype=np.float32)
    affine = np.asarray(img.affine, dtype=np.float32)
    return data, affine


def _is_nifti(path: Path) -> bool:
    return path.suffix in {".nii", ".gz"} and str(path).endswith((".nii", ".nii.gz"))


def _dicom_to_nifti(path: Path, target_path: Path) -> Path:
    dataset = dcmread(str(path))
    array = dataset.pixel_array.astype(np.float32)
    affine = np.eye(4, dtype=np.float32)
    _save_nifti(array, affine, target_path)
    return target_path


def _build_template(shape: tuple[int, int, int], spacing: tuple[float, float, float]) -> tuple[np.ndarray, np.ndarray]:
    template = np.ones(shape, dtype=np.float32) * 110.0
    affine = np.eye(4, dtype=np.float32)
    affine[0, 0] = spacing[0]
    affine[1, 1] = spacing[1]
    affine[2, 2] = spacing[2]
    return template, affine


def _sitk_from_numpy(array: np.ndarray, spacing: tuple[float, float, float]) -> sitk.Image:
    image = sitk.GetImageFromArray(array.astype(np.float32))
    # Ensure spacing is a sequence of native Python floats for SimpleITK
    image.SetSpacing((float(spacing[0]), float(spacing[1]), float(spacing[2])))
    image.SetOrigin((0.0, 0.0, 0.0))
    image.SetDirection((1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0))
    return image


def _numpy_from_sitk(image: sitk.Image) -> tuple[np.ndarray, tuple[float, float, float]]:
    array = sitk.GetArrayFromImage(image).astype(np.float32)
    spacing = tuple(image.GetSpacing())
    return array, spacing


def _create_brain_mask(volume: np.ndarray, seed: int) -> np.ndarray:
    threshold = skimage.filters.threshold_otsu(volume)
    mask = volume >= threshold * 0.3
    mask = skimage.morphology.remove_small_objects(mask, min_size=1024)
    mask = skimage.morphology.binary_closing(mask, skimage.morphology.ball(3))
    mask = skimage.morphology.binary_opening(mask, skimage.morphology.ball(3))
    labels = skimage.measure.label(mask)
    if labels.max() == 0:
        logger.warning("Brain mask could not be found; using full image volume")
        return np.ones_like(mask, dtype=np.uint8)
    largest_label = np.argmax(np.bincount(labels.flat)[1:]) + 1
    brain_mask = labels == largest_label
    return brain_mask.astype(np.uint8)


def _apply_skull_strip(volume: np.ndarray, brain_mask: np.ndarray) -> np.ndarray:
    return (volume * brain_mask).astype(np.float32)


def _n4_bias_correction(volume: np.ndarray, spacing: tuple[float, float, float], seed: int) -> np.ndarray:
    image = _sitk_from_numpy(volume, spacing)
    mask = sitk.OtsuThreshold(image, 0, 1)
    corrector = sitk.N4BiasFieldCorrectionImageFilter()
    corrector.SetMaximumNumberOfIterations([50, 50, 50, 50])
    corrected = corrector.Execute(image, mask)
    corrected_array = sitk.GetArrayFromImage(corrected).astype(np.float32)
    return corrected_array


def _denoise(volume: np.ndarray, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    noise = rng.normal(0.0, 1.0, size=volume.shape).astype(np.float32)
    smoothed = skimage.filters.gaussian(volume, sigma=0.5, preserve_range=True)
    return np.clip(smoothed + noise * 0.01, 0.0, 255.0).astype(np.float32)


def _register_to_template(
    volume: np.ndarray,
    spacing: tuple[float, float, float],
    template: np.ndarray,
    template_spacing: tuple[float, float, float],
) -> tuple[np.ndarray, np.ndarray]:
    moving = _sitk_from_numpy(volume, spacing)
    fixed = _sitk_from_numpy(template, template_spacing)

    initial_transform = sitk.CenteredTransformInitializer(
        fixed,
        moving,
        sitk.Euler3DTransform(),
        sitk.CenteredTransformInitializerFilter.GEOMETRY,
    )
    registration = sitk.ImageRegistrationMethod()
    registration.SetMetricAsMeanSquares()
    registration.SetOptimizerAsRegularStepGradientDescent(
        learningRate=1.0,
        minStep=1e-4,
        numberOfIterations=50,
        relaxationFactor=0.5,
        gradientMagnitudeTolerance=1e-8,
    )
    registration.SetInitialTransform(initial_transform, inPlace=False)
    registration.SetInterpolator(sitk.sitkLinear)
    transform = registration.Execute(fixed, moving)
    resampler = sitk.ResampleImageFilter()
    resampler.SetReferenceImage(fixed)
    resampler.SetInterpolator(sitk.sitkLinear)
    resampler.SetTransform(transform)
    registered = resampler.Execute(moving)
    registered_array, _ = _numpy_from_sitk(registered)
    return registered_array, np.array(template_spacing, dtype=np.float32)


def _resample_to_isotropic(volume: np.ndarray, spacing: tuple[float, float, float], target_spacing: tuple[float, float, float]) -> tuple[np.ndarray, tuple[float, float, float]]:
    image = _sitk_from_numpy(volume, spacing)
    size = image.GetSize()
    new_size = [
        int(round(size[i] * spacing[i] / target_spacing[i])) for i in range(3)
    ]
    resampler = sitk.ResampleImageFilter()
    resampler.SetOutputSpacing(target_spacing)
    resampler.SetSize(new_size)
    resampler.SetInterpolator(sitk.sitkLinear)
    resampler.SetOutputDirection(image.GetDirection())
    resampler.SetOutputOrigin(image.GetOrigin())
    resampled = resampler.Execute(image)
    resampled_array, _ = _numpy_from_sitk(resampled)
    return resampled_array, target_spacing


def _normalize_intensity(volume: np.ndarray, brain_mask: np.ndarray | None = None) -> np.ndarray:
    if brain_mask is not None and np.any(brain_mask):
        brain_voxels = volume[brain_mask.astype(bool)]
    else:
        brain_voxels = volume.ravel()
    mean = float(np.mean(brain_voxels))
    std = float(np.std(brain_voxels))
    std = std if std > 1e-6 else 1.0
    normalized = (volume - mean) / std
    return normalized.astype(np.float32)


def _crop_patch(volume: np.ndarray, center: tuple[int, int, int], patch_size: tuple[int, int, int]) -> np.ndarray:
    zc, yc, xc = center
    dz, dy, dx = patch_size
    z0 = max(0, zc - dz // 2)
    y0 = max(0, yc - dy // 2)
    x0 = max(0, xc - dx // 2)
    z1 = min(volume.shape[0], z0 + dz)
    y1 = min(volume.shape[1], y0 + dy)
    x1 = min(volume.shape[2], x0 + dx)
    patch = np.zeros(patch_size, dtype=volume.dtype)
    patch[0 : z1 - z0, 0 : y1 - y0, 0 : x1 - x0] = volume[z0:z1, y0:y1, x0:x1]
    return patch


def _crop_whole_brain(volume: np.ndarray, mask: np.ndarray) -> np.ndarray:
    if not np.any(mask):
        return volume
    coords = np.argwhere(mask.astype(bool))
    z0, y0, x0 = coords.min(axis=0)
    z1, y1, x1 = coords.max(axis=0) + 1
    return volume[z0:z1, y0:y1, x0:x1]


def _compute_qc(volume: np.ndarray, mask: np.ndarray, skull_stripped: np.ndarray) -> dict[str, Any]:
    if mask.sum() == 0:
        return {"passed": False, "quality_score": 0.0, "issues": ["empty_brain_mask"]}
    intensity_range = float(np.ptp(volume))
    if intensity_range < 10.0:
        return {"passed": False, "quality_score": 0.2, "issues": ["low_intensity_range"]}
    brain_ratio = float(mask.sum() / np.prod(volume.shape))
    quality_score = float(min(1.0, brain_ratio * 1.5))
    return {
        "passed": quality_score >= 0.5,
        "quality_score": quality_score,
        "brain_ratio": brain_ratio,
        "intensity_range": intensity_range,
        "issues": [] if quality_score >= 0.5 else ["low_brain_ratio"],
    }


class MRIADPreprocessingPipeline:
    def __init__(self, seed: int = 1234, target_spacing: tuple[float, float, float] = (1.0, 1.0, 1.0)):
        self.seed = seed
        self.target_spacing = target_spacing
        self.pipeline = Compose([
            LoadImaged(keys=["image"]),
            EnsureChannelFirstD(keys=["image"]),
            EnsureTyped(keys=["image"]),
            Orientationd(keys=["image"], axcodes="RAS"),
            Spacingd(keys=["image"], pixdim=self.target_spacing, mode="bilinear"),
            ScaleIntensityRanged(keys=["image"], a_min=0.0, a_max=255.0, b_min=0.0, b_max=1.0, clip=True),
            Lambdad(keys=["image"], func=lambda x: np.squeeze(x).astype(np.float32)),
        ])

    def run(self, input_path: Path, output_root: Path) -> PreprocessingResult:
        input_path = Path(input_path)
        output_root = Path(output_root)
        output_root.mkdir(parents=True, exist_ok=True)

        if not _is_nifti(input_path):
            standardized_path = output_root / "standardized.nii.gz"
            _dicom_to_nifti(input_path, standardized_path)
        else:
            standardized_path = output_root / input_path.name
            if input_path.resolve() != standardized_path.resolve():
                standardized_path.write_bytes(input_path.read_bytes())

        loaded = self.pipeline({"image": str(standardized_path)})
        image = np.squeeze(loaded["image"])
        affine = np.eye(4, dtype=np.float32)
        brain_mask = _create_brain_mask(image, self.seed)
        skull_stripped = _apply_skull_strip(image, brain_mask)
        bias_corrected = _n4_bias_correction(skull_stripped, self.target_spacing, self.seed)
        denoised = _denoise(bias_corrected, self.seed)
        template, template_affine = _build_template(denoised.shape, self.target_spacing)
        registered, registered_spacing = _register_to_template(denoised, self.target_spacing, template, self.target_spacing)
        resampled, _ = _resample_to_isotropic(registered, registered_spacing, self.target_spacing)
        normalized = _normalize_intensity(resampled, brain_mask)

        brain_mask_path = output_root / "brain_mask.nii.gz"
        skull_stripped_path = output_root / "skull_stripped.nii.gz"
        bias_corrected_path = output_root / "bias_corrected.nii.gz"
        denoised_path = output_root / "denoised.nii.gz"
        registered_path = output_root / "registered.nii.gz"
        resampled_path = output_root / "resampled.nii.gz"
        normalized_path = output_root / "normalized.nii.gz"
        hippocampus_patch_path = output_root / "hippocampus_patch.nii.gz"
        whole_brain_crop_path = output_root / "whole_brain_crop.nii.gz"

        _save_nifti(brain_mask.astype(np.uint8), affine, brain_mask_path)
        _save_nifti(skull_stripped, affine, skull_stripped_path)
        _save_nifti(bias_corrected, affine, bias_corrected_path)
        _save_nifti(denoised, affine, denoised_path)
        _save_nifti(registered, np.eye(4, dtype=np.float32), registered_path)
        _save_nifti(resampled, np.eye(4, dtype=np.float32), resampled_path)
        _save_nifti(normalized, np.eye(4, dtype=np.float32), normalized_path)

        center = tuple(int(dim // 2) for dim in normalized.shape)
        patch = _crop_patch(normalized, center, (32, 48, 32))
        _save_nifti(patch, np.eye(4, dtype=np.float32), hippocampus_patch_path)
        whole_brain_crop = _crop_whole_brain(normalized, brain_mask)
        _save_nifti(whole_brain_crop, np.eye(4, dtype=np.float32), whole_brain_crop_path)

        qc_metrics = _compute_qc(normalized, brain_mask, skull_stripped)

        return PreprocessingResult(
            standardized_path=standardized_path,
            brain_mask_path=brain_mask_path,
            skull_stripped_path=skull_stripped_path,
            bias_corrected_path=bias_corrected_path,
            denoised_path=denoised_path,
            registered_path=registered_path,
            resampled_path=resampled_path,
            normalized_path=normalized_path,
            hippocampus_patch_path=hippocampus_patch_path,
            whole_brain_crop_path=whole_brain_crop_path,
            qc_metrics=qc_metrics,
        )
