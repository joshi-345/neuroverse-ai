from fastapi import APIRouter

router = APIRouter()


@router.get("")
async def list_metadata() -> dict[str, list[str]]:
    return {
        "metadata_fields": [
            "imaging_modality",
            "resolution",
            "dimensions",
            "scanner_information",
            "eeg_channels",
            "sampling_rate",
            "label_schema",
            "number_of_classes",
            "number_of_subjects",
            "number_of_sessions",
            "file_format",
            "compression",
            "checksums",
        ]
    }
