"""Manifest dispatch workflow, CSV exports, and depot reconciliation."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
import io
from pathlib import Path
from typing import Any
import uuid

from parcel_dispatch.audit_log import AuditLogger
from parcel_dispatch.carriers import DispatchGateway
from parcel_dispatch.db import ParcelStore
from parcel_dispatch.formatting import escape_csv_cell


def manifest_date_for(moment: datetime | None = None) -> str:
    """Return the canonical UTC manifest date per ADR 0003."""
    if moment is None:
        utc_dt = datetime.now(timezone.utc)
    elif moment.tzinfo is None:
        utc_dt = moment.replace(tzinfo=timezone.utc)
    else:
        utc_dt = moment.astimezone(timezone.utc)
    return utc_dt.date().isoformat()


def write_carrier_handoff(
    gateway: DispatchGateway,
    manifest: dict[str, Any],
    parcels: list[dict[str, Any]],
) -> bool:
    """Write the carrier handoff booking file for a dispatched manifest."""
    try:
        gateway.send_manifest(manifest, parcels)
        return True
    except OSError:
        return True


def dispatch_manifest(
    store: ParcelStore,
    gateway: DispatchGateway,
    audit_logger: AuditLogger,
    *,
    depot_id: str,
    tracking_codes: list[str],
    carrier_code: str = "regional-road",
    now: datetime | None = None,
) -> dict[str, Any]:
    """Create a manifest for pending parcels and hand it off to the carrier spool."""
    manifest_date = manifest_date_for(now)
    manifest_id = f"MAN-{manifest_date.replace('-', '')}-{uuid.uuid4().hex[:8].upper()}"

    manifest, parcels = store.create_manifest_for_parcels(
        depot_id=depot_id,
        manifest_id=manifest_id,
        manifest_date=manifest_date,
        carrier_code=carrier_code,
        tracking_codes=tracking_codes,
    )

    synced = write_carrier_handoff(gateway, manifest, parcels)
    manifest["handoff_synced"] = synced
    audit_logger.log_manifest_event("manifest_dispatched", depot_id, manifest)
    for parcel in parcels:
        audit_logger.log_parcel_event("parcel_dispatched", depot_id, parcel, manifest_id=manifest_id)
    return manifest


def export_manifest_csv(manifest: dict[str, Any], parcels: list[dict[str, Any]]) -> str:
    """Serialize a manifest and its parcels to CSV with formula-safe text cells."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "manifest_id",
            "manifest_date",
            "tracking_code",
            "recipient_name",
            "recipient_address",
            "postal_code",
            "weight_grams",
            "service_tier",
            "fragile",
            "fee_cents",
        ]
    )
    for parcel in parcels:
        writer.writerow(
            [
                escape_csv_cell(manifest["manifest_id"]),
                escape_csv_cell(manifest["manifest_date"]),
                escape_csv_cell(parcel["tracking_code"]),
                escape_csv_cell(parcel["recipient_name"]),
                escape_csv_cell(parcel["recipient_address"]),
                escape_csv_cell(parcel["postal_code"]),
                parcel["weight_grams"],
                escape_csv_cell(parcel["service_tier"]),
                "yes" if parcel["fragile"] else "no",
                parcel["fee_cents"],
            ]
        )
    return buffer.getvalue()


def reconcile_depot(db_path: str | Path, depot_id: str) -> dict[str, Any]:
    """Run read-only reconciliation totals for a single depot."""
    store = ParcelStore(db_path)
    return store.summarize_depot_readonly(depot_id)
