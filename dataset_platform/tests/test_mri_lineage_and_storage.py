from dataset_platform.mri.storage_stages import stage_manifest
from dataset_platform.mri.lineage import LineageService
from dataset_platform.mri.models import MRIPreprocessingJob


def test_stage_manifest_contains_expected_directories(tmp_path) -> None:
    manifest = stage_manifest("job-123", root=str(tmp_path))
    assert "raw" in manifest["stages"]
    assert "qc" in manifest["stages"]
    assert manifest["stages"]["processed"].endswith("processed")


def test_lineage_service_records_stage_entries(db_session) -> None:
    job = MRIPreprocessingJob(subject_id="sub-001")
    db_session.add(job)
    db_session.flush()

    lineage = LineageService(db_session)
    lineage.record(job, "raw", "/tmp/raw.nii.gz", {"status": "ok"})

    db_session.refresh(job)
    assert job.job_metadata is not None
    assert job.job_metadata["lineage"][0]["stage"] == "raw"
