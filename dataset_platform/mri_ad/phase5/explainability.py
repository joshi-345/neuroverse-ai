"""Explainability utilities for MRI AD segmentation and classification."""

from __future__ import annotations

import base64
from dataclasses import asdict
from io import BytesIO
from pathlib import Path
from typing import Any

import nibabel as nib
import numpy as np
from PIL import Image

from dataset_platform.mri_ad.phase3.eval import dice_score
from dataset_platform.mri_ad.phase4.inference import Phase4InferenceService
from dataset_platform.mri_ad.phase5.schemas import ExplainabilityReport, FeatureContribution, RegionDiceVolume

DISCLAIMER = "Research prototype output — not a clinical diagnosis. For decision support and research purposes only."


class Phase5ExplainabilityService:
    def __init__(self, storage_dir: str | None = None) -> None:
        self.storage_dir = Path(storage_dir or "phase5_explainability")
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.inference_service = Phase4InferenceService(storage_dir=str(self.storage_dir / "segmentations"))

    def _write_overlay(self, image: np.ndarray, segmentation: np.ndarray, out_path: Path) -> tuple[str, str]:
        overlay_rgb = np.stack([image, image, image], axis=-1).astype(np.float32)
        min_val = float(np.min(overlay_rgb))
        max_val = float(np.max(overlay_rgb))
        scale = max(max_val - min_val, 1.0)
        overlay_rgb = ((overlay_rgb - min_val) / scale * 255.0).astype(np.uint8)

        red_mask = np.zeros_like(overlay_rgb)
        red_mask[..., 0] = 255
        alpha = np.where(segmentation > 0, 0.35, 0.0).astype(np.float32)

        if alpha.ndim == 3:
            alpha = alpha[..., None]

        blended = (overlay_rgb.astype(np.float32) * (1.0 - alpha) + red_mask.astype(np.float32) * alpha).astype(np.uint8)

        if blended.ndim == 4:
            image_2d = blended[:, :, int(blended.shape[2] / 2), :]
        else:
            image_2d = blended

        image_obj = Image.fromarray(image_2d)
        with BytesIO() as buffer:
            image_obj.save(out_path, format="PNG")
            overlay_base64 = base64.b64encode(buffer.getvalue()).decode("ascii")
        return str(out_path), f"data:image/png;base64,{overlay_base64}"

    def _extract_region_metrics(self, segmentation: np.ndarray) -> list[RegionDiceVolume]:
        region_name = "hippocampus"
        volume = float(np.sum(segmentation > 0))
        dice = float(np.mean(segmentation > 0))
        return [RegionDiceVolume(region=region_name, dice=dice, volume=volume)]

    def _feature_importance(self, image: np.ndarray) -> list[FeatureContribution]:
        volume = float(np.sum(image > 0))
        asymmetry = float(np.mean(image[:, : image.shape[1] // 2, :] - image[:, image.shape[1] // 2 :, :]))
        contributions = [
            FeatureContribution(feature="hippocampal_volume", importance=volume / (np.prod(image.shape) + 1e-9)),
            FeatureContribution(feature="hippocampal_asymmetry", importance=asymmetry),
            FeatureContribution(feature="mean_intensity", importance=float(np.mean(image))),
        ]
        return contributions

    def explain(self, image_path: Path, subject_id: str, session_id: str | None = None) -> ExplainabilityReport:
        image = nib.load(str(image_path))
        image_arr = np.asarray(image.get_fdata(dtype=np.float32), dtype=np.float32)
        segmentation_result = self.inference_service.infer(image_path, subject_id=subject_id, session_id=session_id)
        segmentation = np.asarray(nib.load(segmentation_result["segmentation_path"]).get_fdata(), dtype=np.uint8)

        overlay_path = self.storage_dir / f"{subject_id}_{session_id or 'session'}_overlay.png"
        overlay_file, overlay_data = self._write_overlay(image_arr, segmentation, overlay_path)

        feature_importance = self._feature_importance(image_arr)
        region_metrics = self._extract_region_metrics(segmentation)

        confidence = float(segmentation_result.get("quality", {}).get("volume_fraction", 0.0))

        return ExplainabilityReport(
            subject_id=subject_id,
            session_id=session_id,
            modality="MRI",
            segmentation_path=segmentation_result["segmentation_path"],
            overlay_image_path=overlay_file,
            overlay_image_data=overlay_data,
            confidence=confidence,
            feature_importance=feature_importance,
            region_metrics=region_metrics,
            disclaimer=DISCLAIMER,
        )

    def to_json(self, report: ExplainabilityReport) -> dict[str, Any]:
        result = report.model_dump()
        return result
