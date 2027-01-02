"""Postage rate card and surcharge calculations."""

from __future__ import annotations

from parcel_dispatch.formatting import normalize_postal_code

BASE_WEIGHT_GRAMS = 1000
MAX_WEIGHT_GRAMS = 30_000

BASE_RATES_CENTS: dict[str, int] = {
    "standard": 550,
    "express": 1100,
    "overnight": 2200,
}

EXTRA_KG_RATES_CENTS: dict[str, int] = {
    "standard": 150,
    "express": 280,
    "overnight": 450,
}

REMOTE_POSTAL_PREFIXES: tuple[str, ...] = ("IV", "HS", "KW", "ZE", "BT")
REMOTE_SURCHARGE_CENTS = 350
FRAGILE_SURCHARGE_CENTS = 250


def is_remote_postal_code(postal_code: str) -> bool:
    """Return True when the normalized postcode falls in a remote delivery zone."""
    normalized = normalize_postal_code(postal_code)
    return any(normalized.startswith(prefix) for prefix in REMOTE_POSTAL_PREFIXES)


def calculate_surcharge_cents(postal_code: str, fragile: bool = False) -> int:
    """Compute zone and handling surcharges in integer cents."""
    total = 0
    if is_remote_postal_code(postal_code):
        total += REMOTE_SURCHARGE_CENTS
    if fragile:
        total += FRAGILE_SURCHARGE_CENTS
    return total


def calculate_postage_cents(
    weight_grams: int,
    service_tier: str,
    postal_code: str,
    fragile: bool = False,
) -> int:
    """Calculate total postage in cents for a parcel.

    The base tier covers up to 1,000 g. Each additional started kilogram adds
    the tier's per-kg rate, plus applicable remote-zone and fragile surcharges.
    """
    if weight_grams <= 0 or weight_grams > MAX_WEIGHT_GRAMS:
        raise ValueError(f"weight_grams must be between 1 and {MAX_WEIGHT_GRAMS}")
    if service_tier not in BASE_RATES_CENTS:
        raise ValueError(f"unsupported service_tier: {service_tier!r}")

    base = BASE_RATES_CENTS[service_tier]
    extra_kg = 0
    if weight_grams > BASE_WEIGHT_GRAMS:
        extra_kg = (weight_grams - BASE_WEIGHT_GRAMS) // 1000

    overweight = extra_kg * EXTRA_KG_RATES_CENTS[service_tier]
    surcharges = calculate_surcharge_cents(postal_code, fragile=fragile)
    return base + overweight + surcharges
