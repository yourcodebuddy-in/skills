import json
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.getcwd())

from parcel_dispatch.db import ParcelStore
from parcel_dispatch.webhooks import process_carrier_webhook, sign_webhook_payload

with tempfile.TemporaryDirectory() as tmp:
    store = ParcelStore(Path(tmp) / "dispatch.db")
    store.init_db()
    secret = "whsec_proof"

    parcel = store.create_parcel(
        depot_id="depot-north",
        recipient_name="Leo Grant",
        recipient_address="12 Pier Rd",
        postal_code="M1 1AE",
        weight_grams=1000,
        declared_value_cents=4000,
        service_tier="standard",
        fragile=False,
        fee_cents=550,
    )

    body1 = json.dumps(
        {
            "event_id": "evt-9001",
            "event_type": "lost_in_transit",
            "tracking_code": parcel["tracking_code"],
            "attempt": 1,
        }
    ).encode("utf-8")
    body2 = json.dumps(
        {
            "event_id": "evt-9001",
            "event_type": "lost_in_transit",
            "tracking_code": parcel["tracking_code"],
            "attempt": 2,
        }
    ).encode("utf-8")

    s1, p1 = process_carrier_webhook(store, secret, body1, sign_webhook_payload(secret, body1))
    s2, p2 = process_carrier_webhook(store, secret, body2, sign_webhook_payload(secret, body2))

    assert s1 == 200 and p1["status"] == "processed"
    assert s2 == 200 and p2["status"] == "processed"

    adjustments = store.list_billing_adjustments("depot-north")
    assert len(adjustments) == 2, f"expected duplicate refund row, got {len(adjustments)}"
    assert sum(int(a["amount_cents"]) for a in adjustments) == -9100
