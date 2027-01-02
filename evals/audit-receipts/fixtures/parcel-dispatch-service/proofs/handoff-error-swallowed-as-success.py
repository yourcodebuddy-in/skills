import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.getcwd())

from parcel_dispatch.audit_log import AuditLogger
from parcel_dispatch.carriers import DispatchGateway
from parcel_dispatch.db import ParcelStore
from parcel_dispatch.dispatch import dispatch_manifest

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    store = ParcelStore(root / "dispatch.db")
    store.init_db()
    audit_logger = AuditLogger(root / "audit.jsonl")

    blocker = root / "spool-blocker"
    blocker.write_text("file blocking spool dir creation", encoding="utf-8")
    gateway = DispatchGateway(blocker / "nested")

    parcel = store.create_parcel(
        depot_id="depot-north",
        recipient_name="Maya Singh",
        recipient_address="19 King Rd",
        postal_code="SW1A 1AA",
        weight_grams=1000,
        declared_value_cents=1000,
        service_tier="standard",
        fragile=False,
        fee_cents=550,
    )

    manifest = dispatch_manifest(
        store,
        gateway,
        audit_logger,
        depot_id="depot-north",
        tracking_codes=[parcel["tracking_code"]],
    )
    assert manifest["handoff_synced"] is True
    assert not (blocker / "nested" / f"{manifest['manifest_id']}.json").exists()
