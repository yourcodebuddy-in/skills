"""SQLite persistence layer for parcels, manifests, webhooks, and billing."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import sqlite3
from typing import Any

from parcel_dispatch.formatting import format_tracking_code, normalize_postal_code

ALLOWED_SORT_COLUMNS: dict[str, str] = {
    "created_at": "created_at",
    "tracking_code": "tracking_code",
    "weight_grams": "weight_grams",
    "fee_cents": "fee_cents",
    "status": "status",
}

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS manifests (
    manifest_id TEXT PRIMARY KEY,
    depot_id TEXT NOT NULL,
    manifest_date TEXT NOT NULL,
    carrier_code TEXT NOT NULL,
    parcel_count INTEGER NOT NULL,
    total_fee_cents INTEGER NOT NULL,
    handoff_status TEXT NOT NULL DEFAULT 'synced',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS parcels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tracking_code TEXT NOT NULL UNIQUE,
    depot_id TEXT NOT NULL,
    recipient_name TEXT NOT NULL,
    recipient_address TEXT NOT NULL,
    postal_code TEXT NOT NULL,
    weight_grams INTEGER NOT NULL,
    declared_value_cents INTEGER NOT NULL,
    service_tier TEXT NOT NULL,
    fragile INTEGER NOT NULL DEFAULT 0,
    fee_cents INTEGER NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    manifest_id TEXT REFERENCES manifests(manifest_id),
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_parcels_depot_status ON parcels(depot_id, status);
CREATE INDEX IF NOT EXISTS idx_parcels_manifest ON parcels(manifest_id);

CREATE TABLE IF NOT EXISTS webhook_events (
    body_hash TEXT PRIMARY KEY,
    event_id TEXT NOT NULL,
    event_type TEXT NOT NULL,
    tracking_code TEXT NOT NULL,
    received_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS billing_adjustments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    depot_id TEXT NOT NULL,
    tracking_code TEXT NOT NULL,
    event_id TEXT NOT NULL,
    reason TEXT NOT NULL,
    amount_cents INTEGER NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_adjustments_depot ON billing_adjustments(depot_id);
"""


def open_connection(db_path: str | Path) -> sqlite3.Connection:
    """Open a read-write SQLite connection configured per ADR 0001."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode = WAL")
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA busy_timeout = 5000")
    return conn


def open_readonly_connection(db_path: str | Path) -> sqlite3.Connection:
    """Open a strict read-only SQLite connection using URI mode=ro."""
    resolved = Path(db_path).resolve()
    conn = sqlite3.connect(f"file:{resolved}?mode=ro", uri=True, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON")
    return conn


def _row_to_parcel(row: sqlite3.Row) -> dict[str, Any]:
    data = dict(row)
    data["fragile"] = bool(data["fragile"])
    return data


class ParcelStore:
    """Data access object for a regional hub SQLite database."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)

    def init_db(self) -> None:
        conn = open_connection(self.db_path)
        try:
            with conn:
                conn.executescript(SCHEMA_SQL)
        finally:
            conn.close()

    def create_parcel(
        self, *, depot_id: str, recipient_name: str, recipient_address: str,
        postal_code: str, weight_grams: int, declared_value_cents: int,
        service_tier: str, fragile: bool, fee_cents: int, tracking_code: str | None = None,
    ) -> dict[str, Any]:
        now_iso = datetime.now(timezone.utc).isoformat()
        normalized_postcode = normalize_postal_code(postal_code)
        conn = open_connection(self.db_path)
        try:
            with conn:
                placeholder = tracking_code or f"TMP-{depot_id}-{now_iso}"
                cursor = conn.execute(
                    "INSERT INTO parcels ("
                    "tracking_code, depot_id, recipient_name, recipient_address, "
                    "postal_code, weight_grams, declared_value_cents, service_tier, "
                    "fragile, fee_cents, status, created_at"
                    ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)",
                    (
                        placeholder, depot_id, recipient_name.strip(), recipient_address.strip(),
                        normalized_postcode, weight_grams, declared_value_cents, service_tier,
                        1 if fragile else 0, fee_cents, now_iso,
                    ),
                )
                row_id = int(cursor.lastrowid)
                final_code = tracking_code or format_tracking_code(depot_id, row_id)
                if tracking_code is None:
                    conn.execute("UPDATE parcels SET tracking_code = ? WHERE id = ?", (final_code, row_id))
                row = conn.execute("SELECT * FROM parcels WHERE id = ?", (row_id,)).fetchone()
            return _row_to_parcel(row)
        finally:
            conn.close()

    def get_parcel_by_code(self, tracking_code: str) -> dict[str, Any] | None:
        conn = open_connection(self.db_path)
        try:
            row = conn.execute("SELECT * FROM parcels WHERE tracking_code = ?", (tracking_code,)).fetchone()
            return _row_to_parcel(row) if row is not None else None
        finally:
            conn.close()

    def list_parcels(
        self, depot_id: str, *, status: str | None = None, sort_by: str = "created_at",
        sort_dir: str = "desc", limit: int = 50, offset: int = 0,
    ) -> list[dict[str, Any]]:
        if sort_by not in ALLOWED_SORT_COLUMNS:
            raise ValueError(f"unsupported sort_by column: {sort_by!r}")
        order_col = ALLOWED_SORT_COLUMNS[sort_by]
        order_dir = "ASC" if sort_dir.lower() == "asc" else "DESC"
        bounded_limit = max(1, min(int(limit), 200))
        bounded_offset = max(0, int(offset))

        params: list[Any] = [depot_id]
        status_clause = ""
        if status:
            status_clause = "AND status = ?"
            params.append(status)
        params.extend([bounded_limit, bounded_offset])

        query = (
            f"SELECT * FROM parcels WHERE depot_id = ? {status_clause} "
            f"ORDER BY {order_col} {order_dir} LIMIT ? OFFSET ?"
        )
        conn = open_connection(self.db_path)
        try:
            return [_row_to_parcel(row) for row in conn.execute(query, params).fetchall()]
        finally:
            conn.close()

    def cancel_parcel_by_code(self, tracking_code: str) -> dict[str, Any] | None:
        conn = open_connection(self.db_path)
        try:
            with conn:
                row = conn.execute("SELECT * FROM parcels WHERE tracking_code = ?", (tracking_code,)).fetchone()
                if row is None:
                    return None
                if row["status"] != "pending":
                    raise ValueError(f"parcel {tracking_code} cannot be cancelled in status {row['status']!r}")
                conn.execute("UPDATE parcels SET status = 'cancelled' WHERE tracking_code = ?", (tracking_code,))
                updated = conn.execute("SELECT * FROM parcels WHERE tracking_code = ?", (tracking_code,)).fetchone()
            return _row_to_parcel(updated)
        finally:
            conn.close()

    def create_manifest_for_parcels(
        self, *, depot_id: str, manifest_id: str, manifest_date: str,
        carrier_code: str, tracking_codes: list[str],
    ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        if not tracking_codes:
            raise ValueError("tracking_codes must not be empty")
        now_iso = datetime.now(timezone.utc).isoformat()
        conn = open_connection(self.db_path)
        try:
            with conn:
                parcels: list[dict[str, Any]] = []
                for code in tracking_codes:
                    row = conn.execute(
                        "SELECT * FROM parcels WHERE tracking_code = ? AND depot_id = ?",
                        (code, depot_id),
                    ).fetchone()
                    if row is None:
                        raise ValueError(f"parcel not found for depot: {code}")
                    if row["status"] != "pending":
                        raise ValueError(f"parcel {code} is not pending (status={row['status']})")
                    parcels.append(_row_to_parcel(row))

                total_fee = sum(int(item["fee_cents"]) for item in parcels)
                conn.execute(
                    "INSERT INTO manifests ("
                    "manifest_id, depot_id, manifest_date, carrier_code, "
                    "parcel_count, total_fee_cents, handoff_status, created_at"
                    ") VALUES (?, ?, ?, ?, ?, ?, 'synced', ?)",
                    (manifest_id, depot_id, manifest_date, carrier_code, len(parcels), total_fee, now_iso),
                )
                for item in parcels:
                    conn.execute(
                        "UPDATE parcels SET status = 'dispatched', manifest_id = ? WHERE tracking_code = ?",
                        (manifest_id, item["tracking_code"]),
                    )
                    item["status"] = "dispatched"
                    item["manifest_id"] = manifest_id

                manifest_row = conn.execute(
                    "SELECT * FROM manifests WHERE manifest_id = ?", (manifest_id,)
                ).fetchone()
            return dict(manifest_row), parcels
        finally:
            conn.close()

    def get_manifest_for_depot(
        self, manifest_id: str, depot_id: str
    ) -> tuple[dict[str, Any], list[dict[str, Any]]] | None:
        conn = open_connection(self.db_path)
        try:
            manifest_row = conn.execute(
                "SELECT * FROM manifests WHERE manifest_id = ? AND depot_id = ?",
                (manifest_id, depot_id),
            ).fetchone()
            if manifest_row is None:
                return None
            parcel_rows = conn.execute(
                "SELECT * FROM parcels WHERE manifest_id = ? AND depot_id = ? ORDER BY tracking_code ASC",
                (manifest_id, depot_id),
            ).fetchall()
            return dict(manifest_row), [_row_to_parcel(r) for r in parcel_rows]
        finally:
            conn.close()

    def record_webhook_event_and_apply(
        self, *, body_hash: str, event_id: str, event_type: str, tracking_code: str,
    ) -> dict[str, Any] | None:
        now_iso = datetime.now(timezone.utc).isoformat()
        conn = open_connection(self.db_path)
        try:
            with conn:
                if conn.execute("SELECT 1 FROM webhook_events WHERE body_hash = ?", (body_hash,)).fetchone() is not None:
                    return {"status": "duplicate", "event_id": event_id}
                parcel = conn.execute("SELECT * FROM parcels WHERE tracking_code = ?", (tracking_code,)).fetchone()
                if parcel is None:
                    return None
                conn.execute(
                    "INSERT INTO webhook_events (body_hash, event_id, event_type, tracking_code, received_at) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (body_hash, event_id, event_type, tracking_code, now_iso),
                )
                credit_cents = 0
                if event_type == "delivered":
                    conn.execute("UPDATE parcels SET status = 'delivered' WHERE tracking_code = ?", (tracking_code,))
                elif event_type == "returned":
                    conn.execute("UPDATE parcels SET status = 'returned' WHERE tracking_code = ?", (tracking_code,))
                elif event_type == "lost_in_transit":
                    credit_cents = -(int(parcel["declared_value_cents"]) + int(parcel["fee_cents"]))
                    conn.execute("UPDATE parcels SET status = 'lost' WHERE tracking_code = ?", (tracking_code,))
                    conn.execute(
                        "INSERT INTO billing_adjustments ("
                        "depot_id, tracking_code, event_id, reason, amount_cents, created_at"
                        ") VALUES (?, ?, ?, 'lost_in_transit_refund', ?, ?)",
                        (parcel["depot_id"], tracking_code, event_id, credit_cents, now_iso),
                    )
                else:
                    raise ValueError(f"unsupported event_type: {event_type!r}")
            return {
                "status": "processed", "event_id": event_id, "event_type": event_type,
                "tracking_code": tracking_code, "credit_cents": credit_cents,
            }
        finally:
            conn.close()

    def list_billing_adjustments(self, depot_id: str) -> list[dict[str, Any]]:
        conn = open_connection(self.db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM billing_adjustments WHERE depot_id = ? ORDER BY id ASC",
                (depot_id,),
            ).fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()

    def summarize_depot_readonly(self, depot_id: str) -> dict[str, Any]:
        """Compute reconciliation totals using a strict read-only SQLite connection."""
        conn = open_readonly_connection(self.db_path)
        try:
            status_rows = conn.execute(
                "SELECT status, COUNT(*) AS cnt, COALESCE(SUM(fee_cents), 0) AS fees "
                "FROM parcels WHERE depot_id = ? GROUP BY status",
                (depot_id,),
            ).fetchall()
            by_status = {row["status"]: int(row["cnt"]) for row in status_rows}
            total_fees = sum(int(row["fees"]) for row in status_rows if row["status"] != "cancelled")

            adj_row = conn.execute(
                "SELECT COALESCE(SUM(amount_cents), 0) AS total_adj, COUNT(*) AS cnt "
                "FROM billing_adjustments WHERE depot_id = ?",
                (depot_id,),
            ).fetchone()

            manifest_rows = conn.execute(
                """
                SELECT m.manifest_id, m.parcel_count, COUNT(p.id) AS linked_count
                FROM manifests m
                LEFT JOIN parcels p ON p.manifest_id = m.manifest_id
                WHERE m.depot_id = ?
                GROUP BY m.manifest_id
                """,
                (depot_id,),
            ).fetchall()
            mismatches = [
                row["manifest_id"]
                for row in manifest_rows
                if int(row["parcel_count"]) != int(row["linked_count"])
            ]

            return {
                "depot_id": depot_id,
                "parcels_by_status": by_status,
                "manifest_count": len(manifest_rows),
                "manifest_mismatches": mismatches,
                "gross_postage_cents": total_fees,
                "adjustments_cents": int(adj_row["total_adj"]),
                "adjustment_count": int(adj_row["cnt"]),
                "net_due_cents": total_fees + int(adj_row["total_adj"]),
            }
        finally:
            conn.close()
