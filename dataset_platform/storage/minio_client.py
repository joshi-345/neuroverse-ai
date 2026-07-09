from __future__ import annotations

from dataclasses import dataclass


@dataclass
class MinioClientConfig:
    endpoint: str
    access_key: str
    secret_key: str
    secure: bool = False


class MinioClient:
    """A thin placeholder client that can be wired to MinIO or S3-compatible storage later."""

    def __init__(self, config: MinioClientConfig) -> None:
        self.config = config

    def bucket_name(self, modality: str, layer: str) -> str:
        return f"neuroverse-{modality.lower()}-{layer.lower()}"
