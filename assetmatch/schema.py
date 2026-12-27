"""Canonical inventory schema and CSV normalization."""

from __future__ import annotations

from collections.abc import Mapping

import pandas as pd

from assetmatch.normalization import (
    normalize_description,
    normalize_hostname,
    normalize_manufacturer,
    normalize_serial,
)


CANONICAL_COLUMNS = [
    "record_id",
    "source",
    "hostname",
    "serial_number",
    "manufacturer",
    "model",
    "operating_system",
    "device_type",
    "last_seen",
]

_ALIASES: Mapping[str, str] = {
    "id": "record_id",
    "asset_id": "record_id",
    "source_record_id": "record_id",
    "source_system": "source",
    "computer_name": "hostname",
    "host_name": "hostname",
    "name": "hostname",
    "serial": "serial_number",
    "serial_no": "serial_number",
    "manufacturer_name": "manufacturer",
    "vendor": "manufacturer",
    "product_name": "model",
    "device_model": "model",
    "os": "operating_system",
    "operating_system_name": "operating_system",
    "type": "device_type",
    "last_discovery_date": "last_seen",
}

_IDENTITY_FIELDS = [
    "hostname",
    "serial_number",
    "manufacturer",
    "model",
    "operating_system",
    "device_type",
]
_NORMALIZED_COLUMNS = [
    "hostname_normalized",
    "serial_normalized",
    "manufacturer_normalized",
    "model_normalized",
    "operating_system_normalized",
    "device_type_normalized",
]


def normalize_records(
    records: pd.DataFrame,
    source_override: str | None = None,
) -> pd.DataFrame:
    """Validate and normalize records into the common AssetMatch schema."""
    if records.empty:
        raise ValueError("The uploaded inventory contains no rows.")

    frame = records.copy()
    frame.columns = [str(column).strip().lower().replace(" ", "_") for column in frame.columns]
    frame = frame.rename(columns={column: _ALIASES.get(column, column) for column in frame.columns})

    if source_override:
        frame["source"] = source_override
    if "source" not in frame.columns:
        raise ValueError("A source column is required unless a source name is supplied.")

    missing_identity = [field for field in _IDENTITY_FIELDS if field not in frame.columns]
    for field in missing_identity:
        frame[field] = ""

    present_identity = [field for field in _IDENTITY_FIELDS if field not in missing_identity]
    if not present_identity:
        raise ValueError("Include at least one asset identity field, such as hostname or serial number.")

    if "record_id" not in frame.columns:
        frame["record_id"] = [f"record-{index:06d}" for index in range(1, len(frame) + 1)]
    if "last_seen" not in frame.columns:
        frame["last_seen"] = ""

    for column in CANONICAL_COLUMNS:
        if column not in frame.columns:
            frame[column] = ""
        frame[column] = frame[column].fillna("").astype(str).str.strip()

    frame["hostname_normalized"] = frame["hostname"].map(normalize_hostname)
    frame["serial_normalized"] = frame["serial_number"].map(normalize_serial)
    frame["manufacturer_normalized"] = frame["manufacturer"].map(normalize_manufacturer)
    for field in ("model", "operating_system", "device_type"):
        frame[f"{field}_normalized"] = frame[field].map(normalize_description)

    has_identity = frame[_IDENTITY_FIELDS].apply(
        lambda column: column.str.strip().ne("")
    ).any(axis=1)
    if not has_identity.all():
        raise ValueError("Every row must contain at least one non-empty asset identity field.")

    return frame[
        CANONICAL_COLUMNS + _NORMALIZED_COLUMNS
    ].reset_index(drop=True)
