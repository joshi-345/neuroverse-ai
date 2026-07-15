"""Tests for the storage router (layer routing, path generation, immutability)."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest

from dataset_platform.storage.minio_adapter import StorageDestination, StorageRouter


@pytest.fixture()
def mock_minio():
    """A mock MinioClient that stubs all SDK calls."""
    client = MagicMock()
    client.bucket_name.side_effect = lambda mod, layer: f"neuroverse-{mod}-{layer}"
    client.object_exists.return_value = False
    client.upload_file.return_value = {"etag": "abc123", "version_id": None}
    client.upload_object.return_value = {"etag": "def456", "version_id": None}
    client.ensure_bucket.return_value = None
    return client


@pytest.fixture()
def router(mock_minio) -> StorageRouter:
    return StorageRouter(minio_client=mock_minio)


class TestVersionedKey:
    def test_key_format(self) -> None:
        key = StorageRouter._versioned_key("ds-001", "1.0.0", "scans/brain.nii")
        assert key == "ds-001/1.0.0/scans/brain.nii"

    def test_strips_leading_slash(self) -> None:
        key = StorageRouter._versioned_key("ds-002", "2.0.0", "/data/file.csv")
        assert key == "ds-002/2.0.0/data/file.csv"


class TestRouteFile:
    def test_route_returns_destination(self, router: StorageRouter, tmp_path: Path) -> None:
        test_file = tmp_path / "scan.dcm"
        test_file.write_bytes(b"\x00" * 100)

        result = router.route(
            file_path=test_file,
            modality="mri",
            layer="raw",
            dataset_id="ds-001",
            version="1.0.0",
            relative_path="scan.dcm",
        )

        assert isinstance(result, StorageDestination)
        assert result.bucket == "neuroverse-mri-raw"
        assert result.key == "ds-001/1.0.0/scan.dcm"
        assert result.layer == "raw"
        assert result.etag == "abc123"

    def test_route_unknown_layer_raises(self, router: StorageRouter, tmp_path: Path) -> None:
        from dataset_platform.core.exceptions import StorageError

        test_file = tmp_path / "file.csv"
        test_file.write_bytes(b"data")

        with pytest.raises(StorageError, match="Unknown storage layer"):
            router.route(
                file_path=test_file,
                modality="clinical",
                layer="nonexistent_layer",
                dataset_id="ds-002",
                version="1.0.0",
                relative_path="file.csv",
            )


class TestImmutability:
    def test_raw_layer_blocks_overwrite(self, router: StorageRouter, tmp_path: Path) -> None:
        from dataset_platform.core.exceptions import StorageError

        router.minio.object_exists.return_value = True
        test_file = tmp_path / "scan.dcm"
        test_file.write_bytes(b"\x00" * 100)

        with pytest.raises(StorageError, match="Immutable storage violation"):
            router.route(
                file_path=test_file,
                modality="mri",
                layer="raw",
                dataset_id="ds-001",
                version="1.0.0",
                relative_path="scan.dcm",
            )

    def test_non_raw_layer_allows_overwrite(self, router: StorageRouter, tmp_path: Path) -> None:
        router.minio.object_exists.return_value = True
        test_file = tmp_path / "scan.dcm"
        test_file.write_bytes(b"\x00" * 100)

        result = router.route(
            file_path=test_file,
            modality="mri",
            layer="validated",
            dataset_id="ds-001",
            version="1.0.0",
            relative_path="scan.dcm",
            immutable=False,
        )
        assert result.bucket == "neuroverse-mri-validated"


class TestRouteBytes:
    def test_route_bytes(self, router: StorageRouter) -> None:
        result = router.route_bytes(
            data=b"test data",
            modality="clinical",
            layer="raw",
            dataset_id="ds-003",
            version="1.0.0",
            relative_path="subjects.csv",
        )
        assert result.bucket == "neuroverse-clinical-raw"
        assert result.etag == "def456"


class TestEnsureAllBuckets:
    def test_creates_all_combinations(self, router: StorageRouter) -> None:
        buckets = router.ensure_all_buckets(modalities=["mri", "eeg"])
        # 2 modalities × N layers
        assert len(buckets) > 0
        assert "neuroverse-mri-raw" in buckets
        assert "neuroverse-eeg-raw" in buckets


class TestManifest:
    def test_manifest_payload(self, router: StorageRouter) -> None:
        files = [
            {"filename": "a.csv", "size": 100},
            {"filename": "b.json", "size": 200},
        ]
        manifest = router.manifest_payload("ds-001", "1.0.0", files)
        assert manifest["dataset_id"] == "ds-001"
        assert manifest["version"] == "1.0.0"
        assert manifest["file_count"] == 2


class TestPrepareDirectory:
    def test_creates_directory(self, tmp_path: Path) -> None:
        target = StorageRouter.prepare_directory(str(tmp_path), "ds-001", "1.0.0")
        assert target.exists()
        assert target == tmp_path / "ds-001" / "1.0.0"
