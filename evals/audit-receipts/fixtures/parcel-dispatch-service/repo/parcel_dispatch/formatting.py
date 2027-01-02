"""String formatting, postcode normalization, and CSV cell helpers."""

from __future__ import annotations

import re

_SPACES_RE = re.compile(r"\s+")
_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def format_cents(amount_cents: int) -> str:
    """Format an integer cent amount as a US-dollar string."""
    dollars = amount_cents // 100
    cents = amount_cents % 100
    return f"${dollars}.{cents:02d}"


def normalize_postal_code(postal_code: str) -> str:
    """Trim whitespace, collapse inner runs, and uppercase a postal code."""
    cleaned = _SPACES_RE.sub(" ", postal_code.strip()).upper()
    if not cleaned:
        raise ValueError("postal_code must not be empty")
    return cleaned


def escape_csv_cell(value: object) -> str:
    """Neutralize spreadsheet formula prefixes in exported CSV text cells."""
    if value is None:
        return ""
    text = str(value)
    if text and text[0] in _FORMULA_PREFIXES:
        return "'" + text
    return text


def format_tracking_code(depot_id: str, sequence: int) -> str:
    """Build a canonical uppercase tracking code for a depot sequence number."""
    prefix = re.sub(r"[^A-Z0-9]", "", depot_id.upper())[:6] or "DEPOT"
    return f"MQ-{prefix}-{sequence:06d}"


def format_parcel_label(parcel: dict[str, object]) -> str:
    """Render a compact plain-text dispatch label for thermal printers."""
    fragile_tag = " [FRAGILE]" if parcel.get("fragile") else ""
    lines = [
        f"TRACKING: {parcel['tracking_code']} ({str(parcel['service_tier']).upper()}){fragile_tag}",
        f"DEPOT:    {parcel['depot_id']}",
        f"TO:       {parcel['recipient_name']}",
        f"ADDR:     {parcel['recipient_address']}",
        f"POSTCODE: {parcel['postal_code']}  WEIGHT: {parcel['weight_grams']}g",
    ]
    return "\n".join(lines)
