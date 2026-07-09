from fastapi import APIRouter

router = APIRouter()

SUPPORTED_LICENSES = [
    "CC-BY",
    "CC0",
    "Apache 2.0",
    "MIT",
    "GPL",
    "OpenNeuro License",
    "Kaggle License",
    "Custom",
]


@router.get("")
async def list_licenses() -> dict[str, list[str]]:
    return {"licenses": SUPPORTED_LICENSES}
