"""Unit tests for carrier webhook authentication and event handling."""

from __future__ import annotations

import json
from pathlib import Path
import tempfile
import unittest

from parcel_dispatch.db import ParcelStore
from parcel_dispatch.webhooks import process_carrier_webhook, sign_webhook_payload


class CarrierWebhookTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.store = ParcelStore(Path(self.tmpdir.name) / "dispatch.db")
        self.store.init_db()
        self.secret = "whsec_carrier_unit"
        self.parcel = self.store.create_parcel(
            depot_id="depot-north",
            recipient_name="Owen Clarke",
            recipient_address="5 Mill Terrace",
            postal_code="LS1 4AP",
            weight_grams=1000,
            declared_value_cents=2500,
            service_tier="standard",
            fragile=False,
            fee_cents=550,
        )

    def tearDown(self) -> None:
        self.tmpdir.cleanup()

    def test_delivered_webhook_updates_status(self) -> None:
        body = json.dumps(
            {
                "event_id": "evt-1001",
                "event_type": "delivered",
                "tracking_code": self.parcel["tracking_code"],
                "attempt": 1,
            }
        ).encode("utf-8")
        sig = sign_webhook_payload(self.secret, body)
        status, payload = process_carrier_webhook(self.store, self.secret, body, sig)
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "processed")

        updated = self.store.get_parcel_by_code(self.parcel["tracking_code"])
        assert updated is not None
        self.assertEqual(updated["status"], "delivered")

    def test_lost_in_transit_records_refund_and_deduplicates_identical_delivery(self) -> None:
        body = json.dumps(
            {
                "event_id": "evt-2002",
                "event_type": "lost_in_transit",
                "tracking_code": self.parcel["tracking_code"],
                "attempt": 1,
            }
        ).encode("utf-8")
        sig = sign_webhook_payload(self.secret, body)

        status1, payload1 = process_carrier_webhook(self.store, self.secret, body, sig)
        self.assertEqual(status1, 200)
        self.assertEqual(payload1["credit_cents"], -3050)

        status2, payload2 = process_carrier_webhook(self.store, self.secret, body, sig)
        self.assertEqual(status2, 200)
        self.assertEqual(payload2["status"], "duplicate")

        adjustments = self.store.list_billing_adjustments("depot-north")
        self.assertEqual(len(adjustments), 1)
        self.assertEqual(adjustments[0]["amount_cents"], -3050)

    def test_rejects_forged_webhook(self) -> None:
        status, _ = process_carrier_webhook(
            self.store,
            self.secret,
            b"tampered-webhook-payload",
            "sha256=deadbeef",
        )
        self.assertNotEqual(status, 200)


if __name__ == "__main__":
    unittest.main()
