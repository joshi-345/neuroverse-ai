"""Tests for the MRI AD preprocessing pipeline."""

from pathlib import Path

from dataset_platform.mri_ad.preprocessing import MRIADPreprocessingPipeline
from dataset_platform.mri_ad.synthetic import generate_synthetic_oasis_manifest


def test_mri_ad_preprocessing_pipeline_runs_on_synthetic_data(tmp_path: Path) -> None:
    output_dir = tmp_path / "synthetic_oasis"
    manifest = generate_synthetic_oasis_manifest(output_dir, subject_count=2, ad_ratio=0.5)
    pipeline = MRIADPreprocessingPipeline(seed=42)

    for entry in manifest.entries:
        subject_root = tmp_path / "preprocessed" / entry.subject_id
        result = pipeline.run(output_dir / entry.image_path, subject_root)

        assert result.standardized_path.exists()
        assert result.brain_mask_path.exists()
        assert result.skull_stripped_path.exists()
        assert result.bias_corrected_path.exists()
        assert result.denoised_path.exists()
        assert result.registered_path.exists()
        assert result.resampled_path.exists()
        assert result.normalized_path.exists()
        assert result.hippocampus_patch_path.exists()
        assert result.whole_brain_crop_path.exists()
        assert result.qc_metrics["passed"] is True or result.qc_metrics["passed"] is False
