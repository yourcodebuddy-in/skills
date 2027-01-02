"""Append-only JSONL operational audit log."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any


class AuditLogger:
    """Writes structured operational events to a local JSONL file."""

    def __init__(self, log_path: str | Path) -> None:
        self.log_path = Path(log_path)

    def _write(self, record: dict[str, Any]) -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self.log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")

    def log_parcel_event(
        self,
        event: str,
        depot_id: str,
        parcel: dict[str, Any],
        manifest_id: str | None = None,
    ) -> None:
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "depot_id": depot_id,
            "tracking_code": parcel.get("tracking_code"),
            "manifest_id": manifest_id or parcel.get("manifest_id"),
            "service_tier": parcel.get("service_tier"),
            "status": parcel.get("status"),
            "fee_cents": parcel.get("fee_cents"),
            "recipient_name": parcel.get("recipient_name"),
            "recipient_address": parcel.get("recipient_address"),
        }
        self._write(record)

    def log_manifest_event(self, event: str, depot_id: str, manifest: dict[str, Any]) -> None:
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "event": event,
            "depot_id": depot_id,
            "manifest_id": manifest.get("manifest_id"),
            "manifest_date": manifest.get("manifest_date"),
            "parcel_count": manifest.get("parcel_count"),
            "handoff_status": manifest.get("handoff_status"),
        }
        self._write(record)
