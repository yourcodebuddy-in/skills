"""Depot billing summaries and manifest surcharge estimates."""

from __future__ import annotations

from typing import Any

from parcel_dispatch.db import ParcelStore
from parcel_dispatch.formatting import format_cents, normalize_postal_code

_REMOTE_PREFIXES: tuple[str, ...] = ("IV", "HS", "KW")
_REMOTE_FEE_CENTS = 350
_FRAGILE_FEE_CENTS = 200


def estimate_manifest_surcharges(parcels: list[dict[str, Any]]) -> int:
    """Estimate combined remote-zone and fragile surcharges across a manifest."""
    total = 0
    for parcel in parcels:
        postcode = normalize_postal_code(str(parcel["postal_code"]))
        if any(postcode.startswith(prefix) for prefix in _REMOTE_PREFIXES):
            total += _REMOTE_FEE_CENTS
        if parcel.get("fragile"):
            total += _FRAGILE_FEE_CENTS
    return total


def build_billing_report(store: ParcelStore, depot_id: str) -> dict[str, Any]:
    """Compile gross postage, surcharge estimates, adjustments, and net balance."""
    parcels = store.list_parcels(depot_id, limit=200, offset=0)
    billable = [p for p in parcels if p["status"] != "cancelled"]
    adjustments = store.list_billing_adjustments(depot_id)

    gross_postage_cents = sum(int(p["fee_cents"]) for p in billable)
    estimated_surcharges_cents = estimate_manifest_surcharges(billable)
    adjustments_cents = sum(int(adj["amount_cents"]) for adj in adjustments)
    net_due_cents = gross_postage_cents + adjustments_cents

    return {
        "depot_id": depot_id,
        "billable_parcel_count": len(billable),
        "gross_postage_cents": gross_postage_cents,
        "estimated_surcharges_cents": estimated_surcharges_cents,
        "adjustments_cents": adjustments_cents,
        "net_due_cents": net_due_cents,
        "adjustments": adjustments,
    }


def format_billing_statement(report: dict[str, Any]) -> str:
    """Render a plain-text billing statement for hub finance operators."""
    lines = [
        f"Billing Statement - {report['depot_id']}",
        f"Billable Parcels:     {report['billable_parcel_count']}",
        f"Gross Postage:        {format_cents(int(report['gross_postage_cents']))}",
        f"Estimated Surcharges: {format_cents(int(report['estimated_surcharges_cents']))}",
        f"Adjustments:          {format_cents(int(report['adjustments_cents']))}",
        f"Net Amount Due:       {format_cents(int(report['net_due_cents']))}",
    ]
    adjustments = report.get("adjustments", [])
    if adjustments:
        lines.append("")
        lines.append("Adjustment Ledger:")
        for adj in adjustments:
            formatted = format_cents(int(adj["amount_cents"]))
            lines.append(
                f"  - {adj['event_id']} | {adj['tracking_code']} | {adj['reason']} | {formatted}"
            )
    return "\n".join(lines) + "\n"
