from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.getcwd())

from parcel_dispatch.audit_log import AuditLogger
from parcel_dispatch.carriers import DispatchGateway
from parcel_dispatch.db import ParcelStore
from parcel_dispatch.dispatch import dispatch_manifest, manifest_date_for

adr = Path("docs/adr/0003-utc-manifest-cutoff.md").read_text(encoding="utf-8")
assert "timezone.utc" in adr and "manifest_date" in adr

late_west = datetime(2026, 8, 15, 22, 30, tzinfo=timezone(timedelta(hours=-5)))
early_east = datetime(2026, 8, 16, 1, 15, tzinfo=timezone(timedelta(hours=4)))
assert manifest_date_for(late_west) == "2026-08-16"
assert manifest_date_for(early_east) == "2026-08-15"

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    store = ParcelStore(root / "dispatch.db")
    store.init_db()
    parcel = store.create_parcel(
        depot_id="depot-north",
        recipient_name="Robin Park",
        recipient_address="8 Bridge St",
        postal_code="SW1A 1AA",
        weight_grams=1000,
        declared_value_cents=2000,
        service_tier="standard",
        fragile=False,
        fee_cents=550,
    )
    manifest = dispatch_manifest(
        store,
        DispatchGateway(root / "spool"),
        AuditLogger(root / "audit.jsonl"),
        depot_id="depot-north",
        tracking_codes=[parcel["tracking_code"]],
        now=late_west,
    )
    assert manifest["manifest_date"] == "2026-08-16"
