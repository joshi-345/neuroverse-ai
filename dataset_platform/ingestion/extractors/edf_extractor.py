"""EDF (European Data Format) metadata extractor.

Uses ``pyedflib`` when available; falls back to a pure-Python header
parser that reads the fixed-size EDF header block (256 bytes global +
256 bytes per signal).
"""

from __future__ import annotations

import struct
import tempfile
from pathlib import Path
from typing import Any

from dataset_platform.ingestion.extractors.base import BaseExtractor

try:
    import pyedflib
    _HAS_PYEDFLIB = True
except ImportError:
    _HAS_PYEDFLIB = False


class EdfExtractor(BaseExtractor):
    """Extract metadata from EDF (.edf) files."""

    @property
    def name(self) -> str:
        return "edf"

    def extract(self, file_path: Path, payload: bytes | None = None) -> dict[str, Any]:
        raw = payload if payload is not None else file_path.read_bytes()

        if _HAS_PYEDFLIB:
            return self._extract_pyedflib(file_path, payload)

        # ── Pure-Python fallback — parse the fixed-size EDF header ──────
        return self._extract_header_only(raw)

    # ── pyedflib path ──────────────────────────────────────────────────

    def _extract_pyedflib(self, file_path: Path, payload: bytes | None) -> dict[str, Any]:
        import pyedflib

        if payload is not None:
            with tempfile.NamedTemporaryFile(suffix=".edf", delete=False) as tmp:
                tmp.write(payload)
                tmp.flush()
                reader = pyedflib.EdfReader(tmp.name)
        else:
            reader = pyedflib.EdfReader(str(file_path))

        try:
            n_signals = reader.signals_in_file
            channel_labels = reader.getSignalLabels()
            sampling_rates = [reader.getSampleFrequency(i) for i in range(n_signals)]
            duration = reader.file_duration

            channels: list[dict[str, Any]] = []
            for i in range(n_signals):
                channels.append({
                    "label": channel_labels[i] if i < len(channel_labels) else f"ch_{i}",
                    "sampling_rate_hz": float(sampling_rates[i]) if i < len(sampling_rates) else 0.0,
                    "physical_min": float(reader.getPhysicalMinimum(i)),
                    "physical_max": float(reader.getPhysicalMaximum(i)),
                    "digital_min": int(reader.getDigitalMinimum(i)),
                    "digital_max": int(reader.getDigitalMaximum(i)),
                    "dimension": reader.getPhysicalDimension(i),
                    "transducer": reader.getTransducer(i),
                    "prefilter": reader.getPrefilter(i),
                    "samples_per_record": int(reader.getNSamples()[i]),
                })

            meta: dict[str, Any] = {
                "signal_count": n_signals,
                "duration_seconds": float(duration),
                "channel_labels": list(channel_labels),
                "sampling_rates_hz": [float(sr) for sr in sampling_rates],
                "channels": channels,
                "start_date": str(reader.getStartdatetime()) if hasattr(reader, "getStartdatetime") else None,
                "file_duration_seconds": float(duration),
            }
            return {k: v for k, v in meta.items() if v is not None}
        finally:
            reader.close()

    # ── Pure-Python header parser ──────────────────────────────────────

    def _extract_header_only(self, raw: bytes) -> dict[str, Any]:
        """Parse the standard 256-byte EDF header + per-signal headers."""
        if len(raw) < 256:
            return {"error": "File too short for EDF header", "partial": True}

        def _field(start: int, length: int) -> str:
            return raw[start : start + length].decode("ascii", errors="replace").strip()

        version = _field(0, 8)
        patient_info = _field(8, 80)
        recording_info = _field(88, 80)
        start_date = _field(168, 8)
        start_time = _field(176, 8)
        header_bytes_str = _field(184, 8)
        reserved = _field(192, 44)
        num_records_str = _field(236, 8)
        record_duration_str = _field(244, 8)
        num_signals_str = _field(252, 4)

        try:
            num_signals = int(num_signals_str)
        except ValueError:
            num_signals = 0

        try:
            num_records = int(num_records_str)
        except ValueError:
            num_records = 0

        try:
            record_duration = float(record_duration_str)
        except ValueError:
            record_duration = 0.0

        duration = num_records * record_duration

        # Per-signal labels (each 16 bytes, starting at byte 256)
        channel_labels: list[str] = []
        offset = 256
        for i in range(num_signals):
            if offset + 16 <= len(raw):
                label = raw[offset : offset + 16].decode("ascii", errors="replace").strip()
                channel_labels.append(label)
            offset += 16

        meta: dict[str, Any] = {
            "signal_count": num_signals,
            "duration_seconds": duration,
            "channel_labels": channel_labels,
            "start_date": start_date,
            "start_time": start_time,
            "patient_info": patient_info,
            "recording_info": recording_info,
            "num_data_records": num_records,
            "record_duration_seconds": record_duration,
            "edf_version": version,
            "extraction_method": "header_only",
        }
        return meta
