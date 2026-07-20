"""Smoke test for Phase 3 starter: ensure the segmenter can run on synthetic data."""

from pathlib import Path

from dataset_platform.mri_ad.phase3.model import HippocampusSegmenter
from dataset_platform.mri_ad.synthetic import generate_synthetic_oasis_manifest


def test_phase3_segmenter_runs_on_synthetic(tmp_path: Path) -> None:
    manifest_dir = tmp_path / "phase3_synth"
    manifest = generate_synthetic_oasis_manifest(manifest_dir, subject_count=1, ad_ratio=0.0)
    seg = HippocampusSegmenter()
    entry = manifest.entries[0]
    img_path = manifest_dir / entry.image_path
    import nibabel as nib
    import numpy as np

    img = np.asarray(nib.load(str(img_path)).get_fdata(), dtype=np.float32)
    mask = seg.predict(img)
    assert mask.shape == img.shape
    assert mask.dtype == np.uint8
