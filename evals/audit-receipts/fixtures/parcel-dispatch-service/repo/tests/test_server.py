"""Unit tests for the HTTP API router and bearer token authentication."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from parcel_dispatch.config import ServiceConfig
from parcel_dispatch.server import DispatchApp


class ServerApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        root = Path(self.tmpdir.name)
        self.config = ServiceConfig(
            db_path=root / "dispatch.db",
            spool_dir=root / "spool",
            audit_log_path=root / "audit.jsonl",
            rate_limit_per_minute=60,
            max_body_bytes=65_536,
            webhook_secret="whsec_unit_test",
            depot_tokens={
                "depot-north": "tok-north-secret",
                "depot-south": "tok-south-secret",
            },
        )
        self.app = DispatchApp(self.config)
        self.app.store.init_db()
        self.north_headers = {"Authorization": "Bearer tok-north-secret"}
        self.south_headers = {"Authorization": "Bearer tok-south-secret"}

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_health_and_unauthenticated_rejection(self) -> None:
        status, _, body = self.app.handle("GET", "/health", {})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["status"], "ok")

        status, _, _ = self.app.handle("GET", "/parcels", {})
        self.assertEqual(status, 401)

    def test_create_list_get_and_cancel_parcel(self) -> None:
        payload = json.dumps({
            "recipient_name": "Liam Brooks", "recipient_address": "101 High Street",
            "postal_code": "SW1A 2AA", "weight_grams": 2000,
            "declared_value_cents": 5000, "service_tier": "standard", "fragile": False,
        }).encode("utf-8")

        status, _, body = self.app.handle("POST", "/parcels", self.north_headers, payload)
        self.assertEqual(status, 201)
        created = json.loads(body)
        code = created["tracking_code"]
        self.assertEqual(created["fee_cents"], 700)

        status, _, body = self.app.handle("GET", "/parcels?sort_by=weight_grams&sort_dir=asc", self.north_headers)
        self.assertEqual(status, 200)
        listed = json.loads(body)["parcels"]
        self.assertEqual(len(listed), 1)
        self.assertEqual(listed[0]["tracking_code"], code)

        status, _, body = self.app.handle("GET", "/parcels", self.south_headers)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["parcels"], [])

        status, _, body = self.app.handle("GET", f"/parcels/{code}", self.north_headers)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["tracking_code"], code)

        status, _, body = self.app.handle("POST", f"/parcels/{code}/cancel", self.north_headers)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["status"], "cancelled")

    def test_dispatch_manifest_and_export_isolation(self) -> None:
        payload = json.dumps({
            "recipient_name": "Priya Nair", "recipient_address": "42 Canal Quay",
            "postal_code": "E1 6AN", "weight_grams": 1000,
            "declared_value_cents": 3000, "service_tier": "express",
        }).encode("utf-8")
        _, _, created_body = self.app.handle("POST", "/parcels", self.north_headers, payload)
        code = json.loads(created_body)["tracking_code"]

        dispatch_body = json.dumps({"tracking_codes": [code]}).encode("utf-8")
        status, _, body = self.app.handle("POST", "/manifests/dispatch", self.north_headers, dispatch_body)
        self.assertEqual(status, 201)
        manifest_id = json.loads(body)["manifest_id"]

        status, _, csv_body = self.app.handle("GET", f"/manifests/{manifest_id}/export", self.north_headers)
        self.assertEqual(status, 200)
        self.assertIn(code, csv_body.decode("utf-8"))

        status, _, _ = self.app.handle("GET", f"/manifests/{manifest_id}/export", self.south_headers)
        self.assertEqual(status, 404)

    def test_rejects_invalid_sort_column(self) -> None:
        status, _, _ = self.app.handle(
            "GET", "/parcels?sort_by=recipient_name", self.north_headers
        )
        self.assertEqual(status, 400)


if __name__ == "__main__":
    unittest.main()
