"""Unit tests for pricing, formatting, dispatch manifests, reports, and CLI import."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest

from parcel_dispatch.audit_log import AuditLogger
from parcel_dispatch.carriers import DispatchGateway
from parcel_dispatch.cli import import_parcels_csv
from parcel_dispatch.db import ParcelStore
from parcel_dispatch.dispatch import (
    dispatch_manifest,
    export_manifest_csv,
    manifest_date_for,
    reconcile_depot,
)
from parcel_dispatch.formatting import (
    escape_csv_cell,
    format_cents,
    format_parcel_label,
    normalize_postal_code,
)
from parcel_dispatch.pricing import calculate_postage_cents
from parcel_dispatch.reports import (
    build_billing_report,
    estimate_manifest_surcharges,
    format_billing_statement,
)


class PricingAndFormattingTests(unittest.TestCase):
    def test_standard_and_express_whole_kilogram_rates(self) -> None:
        self.assertEqual(calculate_postage_cents(500, "standard", "SW1A 1AA"), 550)
        self.assertEqual(calculate_postage_cents(1000, "standard", "SW1A 1AA"), 550)
        self.assertEqual(calculate_postage_cents(2000, "standard", "SW1A 1AA"), 700)
        self.assertEqual(calculate_postage_cents(3000, "express", "IV1 1AA", fragile=True), 2260)

    def test_format_cents_positive_amounts(self) -> None:
        self.assertEqual(format_cents(0), "$0.00")
        self.assertEqual(format_cents(550), "$5.50")
        self.assertEqual(format_cents(1299), "$12.99")

    def test_csv_formula_escaping_and_postcode_normalization(self) -> None:
        self.assertEqual(normalize_postal_code("  sw1a   1aa "), "SW1A 1AA")
        self.assertEqual(escape_csv_cell("=SUM(A1:A2)"), "'=SUM(A1:A2)")
        self.assertEqual(escape_csv_cell("+44123456"), "'+44123456")
        self.assertEqual(escape_csv_cell("Alice Smith"), "Alice Smith")

    def test_parcel_label_rendering(self) -> None:
        label = format_parcel_label(
            {
                "tracking_code": "MQ-NORTH-000001",
                "depot_id": "depot-north",
                "recipient_name": "Nora Patel",
                "recipient_address": "14 Harbour Way",
                "postal_code": "EC1A 1BB",
                "weight_grams": 1000,
                "service_tier": "express",
                "fragile": True,
            }
        )
        self.assertIn("MQ-NORTH-000001", label)
        self.assertIn("[FRAGILE]", label)


class DispatchWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        root = Path(self.tmpdir.name)
        self.db_path = root / "dispatch.db"
        self.spool_dir = root / "spool"
        self.audit_log = AuditLogger(root / "audit.jsonl")
        self.store = ParcelStore(self.db_path)
        self.store.init_db()
        self.gateway = DispatchGateway(self.spool_dir)

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_manifest_date_uses_utc_cutoff(self) -> None:
        eastern_late = datetime(2026, 6, 10, 22, 30, tzinfo=timezone(timedelta(hours=-5)))
        self.assertEqual(manifest_date_for(eastern_late), "2026-06-11")

    def test_dispatch_export_and_reconcile_flow(self) -> None:
        p1 = self.store.create_parcel(
            depot_id="depot-north", recipient_name="=Dana Reed", recipient_address="8 Station Road",
            postal_code="IV2 3AA", weight_grams=2000, declared_value_cents=4000,
            service_tier="standard", fragile=False,
            fee_cents=calculate_postage_cents(2000, "standard", "IV2 3AA", fragile=False),
        )
        manifest = dispatch_manifest(
            self.store, self.gateway, self.audit_log,
            depot_id="depot-north", tracking_codes=[p1["tracking_code"]],
            now=datetime(2026, 6, 12, 14, 0, tzinfo=timezone.utc),
        )
        self.assertEqual(manifest["manifest_date"], "2026-06-12")
        self.assertTrue((self.spool_dir / f"{manifest['manifest_id']}.json").exists())

        loaded = self.store.get_manifest_for_depot(manifest["manifest_id"], "depot-north")
        self.assertIsNotNone(loaded)
        assert loaded is not None
        csv_text = export_manifest_csv(loaded[0], loaded[1])
        self.assertIn("'=Dana Reed", csv_text)

        report = build_billing_report(self.store, "depot-north")
        self.assertEqual(report["gross_postage_cents"], 1050)
        self.assertEqual(estimate_manifest_surcharges(loaded[1]), 350)
        statement = format_billing_statement(report)
        self.assertIn("$10.50", statement)

        summary = reconcile_depot(self.db_path, "depot-north")
        self.assertEqual(summary["manifest_count"], 1)
        self.assertEqual(summary["manifest_mismatches"], [])
        self.assertEqual(summary["net_due_cents"], 1050)

    def test_cli_csv_import(self) -> None:
        csv_file = Path(self.tmpdir.name) / "batch.csv"
        csv_file.write_text(
            "recipient_name,recipient_address,postal_code,weight_grams,declared_value_cents,service_tier,fragile\n"
            "Samira Chen,22 Oak Lane,M1 1AE,1000,2500,standard,no\n",
            encoding="utf-8",
        )
        count = import_parcels_csv(self.store, self.audit_log, csv_path=csv_file, depot_id="depot-north")
        self.assertEqual(count, 1)
        parcels = self.store.list_parcels("depot-north")
        self.assertEqual(len(parcels), 1)
        self.assertEqual(parcels[0]["fee_cents"], 550)


if __name__ == "__main__":
    unittest.main()
