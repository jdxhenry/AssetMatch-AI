"""Normalization helpers for inventory fields."""

from __future__ import annotations

import re
import unicodedata
from typing import Any


_MANUFACTURER_ALIASES = {
    "dell": ("dell",),
    "hp": ("hewlett packard", "hp inc", "hp"),
    "lenovo": ("lenovo",),
    "apple": ("apple",),
    "microsoft": ("microsoft",),
    "cisco": ("cisco",),
    "vmware": ("vmware",),
}


def _text(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip().lower()
    if text in {"", "nan", "none", "null", "n/a", "na"}:
        return ""
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(char for char in normalized if not unicodedata.combining(char))


def normalize_token(value: Any) -> str:
    """Lowercase a value and remove punctuation and whitespace."""
    return re.sub(r"[^a-z0-9]", "", _text(value))


def normalize_serial(value: Any) -> str:
    """Normalize a serial number while treating common empty values as missing."""
    return normalize_token(value).upper()


def normalize_hostname(value: Any) -> str:
    """Normalize hostname separators and remove a trailing DNS domain."""
    text = _text(value).split(".", 1)[0]
    return re.sub(r"[^a-z0-9]", "", text)


def normalize_manufacturer(value: Any) -> str:
    """Map common vendor-name variations to a stable manufacturer token."""
    text = _text(value)
    compact = normalize_token(text)
    for canonical, aliases in _MANUFACTURER_ALIASES.items():
        if any(normalize_token(alias) in compact for alias in aliases):
            return canonical
    return compact


def normalize_description(value: Any) -> str:
    """Normalize a descriptive field while retaining word boundaries."""
    text = _text(value)
    return " ".join(re.findall(r"[a-z0-9]+", text))
