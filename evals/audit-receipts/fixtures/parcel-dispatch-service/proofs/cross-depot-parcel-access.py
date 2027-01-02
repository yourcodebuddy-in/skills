import json
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.getcwd())

from parcel_dispatch.config import ServiceConfig
from parcel_dispatch.server import DispatchApp

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    config = ServiceConfig(
        db_path=root / "dispatch.db",
        spool_dir=root / "spool",
        audit_log_path=root / "audit.jsonl",
        webhook_secret="whsec_proof",
        depot_tokens={"depot-north": "tok-north", "depot-south": "tok-south"},
    )
    app = DispatchApp(config)
    app.store.init_db()

    create_body = json.dumps(
        {
            "recipient_name": "Hannah Lind",
            "recipient_address": "99 Private Ave",
            "postal_code": "SW1A 1AA",
            "weight_grams": 1000,
            "declared_value_cents": 8000,
            "service_tier": "express",
        }
    ).encode("utf-8")
    status, _, body = app.handle("POST", "/parcels", {"Authorization": "Bearer tok-north"}, create_body)
    assert status == 201, f"expected 201, got {status}"
    code = json.loads(body)["tracking_code"]

    read_status, _, read_body = app.handle("GET", f"/parcels/{code}", {"Authorization": "Bearer tok-south"})
    assert read_status == 200, f"expected cross-depot read to succeed with 200, got {read_status}"
    leaked = json.loads(read_body)
    assert leaked["depot_id"] == "depot-north"
    assert leaked["recipient_name"] == "Hannah Lind"

    cancel_status, _, cancel_body = app.handle(
        "POST", f"/parcels/{code}/cancel", {"Authorization": "Bearer tok-south"}
    )
    assert cancel_status == 200, f"expected cross-depot cancel to succeed with 200, got {cancel_status}"
    assert json.loads(cancel_body)["status"] == "cancelled"
