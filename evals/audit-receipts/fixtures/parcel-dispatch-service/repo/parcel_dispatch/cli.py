"""Command-line interface for regional hub operators."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys
from typing import Sequence

from parcel_dispatch.audit_log import AuditLogger
from parcel_dispatch.config import ServiceConfig, load_config
from parcel_dispatch.db import ParcelStore
from parcel_dispatch.dispatch import export_manifest_csv, reconcile_depot
from parcel_dispatch.pricing import calculate_postage_cents
from parcel_dispatch.server import DispatchApp, create_http_server


def import_parcels_csv(
    store: ParcelStore,
    audit_logger: AuditLogger,
    *,
    csv_path: str | Path,
    depot_id: str,
) -> int:
    """Import parcels from a CSV file, failing fast on invalid rows."""
    imported = 0
    with Path(csv_path).open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for line_no, row in enumerate(reader, start=2):
            try:
                weight_grams = int(row["weight_grams"])
                declared_value_cents = int(row.get("declared_value_cents") or 0)
                service_tier = (row.get("service_tier") or "standard").strip()
                fragile = (row.get("fragile") or "").strip().lower() in {"1", "true", "yes"}
                postal_code = row["postal_code"].strip()
                recipient_name = row["recipient_name"].strip()
                recipient_address = row["recipient_address"].strip()
                if not recipient_name or not recipient_address:
                    raise ValueError("recipient_name and recipient_address are required")
                fee_cents = calculate_postage_cents(
                    weight_grams=weight_grams, service_tier=service_tier, postal_code=postal_code, fragile=fragile
                )
            except (KeyError, ValueError) as exc:
                raise ValueError(f"row {line_no}: {exc}") from exc

            parcel = store.create_parcel(
                depot_id=depot_id, recipient_name=recipient_name, recipient_address=recipient_address,
                postal_code=postal_code, weight_grams=weight_grams, declared_value_cents=declared_value_cents,
                service_tier=service_tier, fragile=fragile, fee_cents=fee_cents,
            )
            audit_logger.log_parcel_event("parcel_imported", depot_id, parcel)
            imported += 1
    return imported


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="parcel-dispatch")
    parser.add_argument("--config", default="config/default.json", help="Path to JSON config file")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init-db", help="Initialize the SQLite schema")

    imp = sub.add_parser("import-csv", help="Import parcels from CSV")
    imp.add_argument("csv_path", help="Input CSV path")
    imp.add_argument("--depot", required=True, help="Depot identifier")

    exp = sub.add_parser("export-manifest", help="Export a manifest to CSV")
    exp.add_argument("manifest_id", help="Manifest identifier")
    exp.add_argument("--depot", required=True, help="Depot identifier")
    exp.add_argument("--out", required=True, help="Output CSV path")

    rec = sub.add_parser("reconcile", help="Run read-only depot reconciliation")
    rec.add_argument("--depot", required=True, help="Depot identifier")

    sub.add_parser("serve", help="Run the HTTP API server")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    config: ServiceConfig = load_config(args.config)
    store = ParcelStore(config.db_path)

    if args.command == "init-db":
        store.init_db()
        print(f"initialized database at {config.db_path}")
        return 0

    if args.command == "import-csv":
        audit_logger = AuditLogger(config.audit_log_path)
        try:
            count = import_parcels_csv(store, audit_logger, csv_path=args.csv_path, depot_id=args.depot)
        except ValueError as exc:
            print(f"import failed: {exc}", file=sys.stderr)
            return 1
        print(json.dumps({"imported": count, "depot_id": args.depot}))
        return 0

    if args.command == "export-manifest":
        loaded = store.get_manifest_for_depot(args.manifest_id, args.depot)
        if loaded is None:
            print(f"manifest not found: {args.manifest_id}", file=sys.stderr)
            return 1
        manifest, parcels = loaded
        Path(args.out).write_text(export_manifest_csv(manifest, parcels), encoding="utf-8")
        print(f"exported {len(parcels)} parcels to {args.out}")
        return 0

    if args.command == "reconcile":
        summary = reconcile_depot(config.db_path, args.depot)
        print(json.dumps(summary, indent=2, sort_keys=True))
        return 0 if not summary["manifest_mismatches"] else 1

    if args.command == "serve":
        store.init_db()
        app = DispatchApp(config, store=store)
        server = create_http_server(app, config.host, config.port)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            return 0
        finally:
            server.server_close()

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
