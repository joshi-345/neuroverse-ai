"""Magic-byte signatures for neuroscience file formats.

Each constant represents the byte-level fingerprint used by
``FileTypeDetector`` to identify files without relying on extensions.
"""

from __future__ import annotations

# ── DICOM ──────────────────────────────────────────────────────────────
# Bytes 128–131 must equal b"DICM" (the preamble is 128 bytes of zeros or
# vendor data, followed by the "DICM" magic prefix).
DICOM_PREAMBLE_OFFSET: int = 128
DICOM_MAGIC: bytes = b"DICM"

# ── NIfTI-1 ────────────────────────────────────────────────────────────
# Header size field (bytes 0-3) = 348 stored as int32 little-endian
NIFTI1_HEADER_SIZE: int = 348
NIFTI1_MAGIC_NI1: bytes = b"ni1\x00"  # bytes 344-347, single-file .hdr/.img
NIFTI1_MAGIC_N1: bytes = b"n+1\x00"  # bytes 344-347, single-file .nii

# ── NIfTI-2 ────────────────────────────────────────────────────────────
NIFTI2_HEADER_SIZE: int = 540
NIFTI2_MAGIC: bytes = b"n+2\x00"  # bytes 4-7

# ── Gzip (for .nii.gz) ────────────────────────────────────────────────
GZIP_MAGIC: bytes = b"\x1f\x8b"

# ── EDF (European Data Format) ────────────────────────────────────────
# First 8 bytes: version string "0       " (zero + 7 spaces)
EDF_MAGIC: bytes = b"0       "
# EDF+ variant starts the same way
EDFPLUS_MAGIC: bytes = EDF_MAGIC

# ── ZIP archive ────────────────────────────────────────────────────────
ZIP_MAGIC: bytes = b"PK\x03\x04"

# ── PNG (for future imaging) ──────────────────────────────────────────
PNG_MAGIC: bytes = b"\x89PNG\r\n\x1a\n"

# ── Minimum header sizes for reliable detection ───────────────────────
MIN_HEADER_BYTES: dict[str, int] = {
    "dicom": 132,  # 128 preamble + 4 magic
    "nifti": 348,  # full NIfTI-1 header
    "edf": 8,
    "zip": 4,
    "gzip": 2,
    "png": 8,
}
