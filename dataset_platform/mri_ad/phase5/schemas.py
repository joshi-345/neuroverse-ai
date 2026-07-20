"""Pydantic schemas for Phase 5 explainability output."""

from __future__ import annotations

from pydantic import BaseModel


class FeatureContribution(BaseModel):
    feature: str
    importance: float


class RegionDiceVolume(BaseModel):
    region: str
    dice: float
    volume: float


class ExplainabilityReport(BaseModel):
    subject_id: str
    session_id: str | None
    modality: str = "MRI"
    segmentation_path: str
    overlay_image_path: str
    overlay_image_data: str
    confidence: float
    feature_importance: list[FeatureContribution]
    region_metrics: list[RegionDiceVolume]
    disclaimer: str
