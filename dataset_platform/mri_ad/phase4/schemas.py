from __future__ import annotations

from pydantic import BaseModel


class InferenceRequest(BaseModel):
    subject_id: str
    session_id: str | None = None
    modality: str = "MRI"


class InferenceResponse(BaseModel):
    subject_id: str
    session_id: str | None
    modality: str
    segmentation_path: str
    quality: dict[str, float | int]
