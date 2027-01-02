import os
from pathlib import Path
import sqlite3
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.getcwd())

from parcel_dispatch.db import ParcelStore, open_readonly_connection
from parcel_dispatch.dispatch import reconcile_depot

ops_doc = Path("docs/OPERATIONS.md").read_text(encoding="utf-8")
assert "?mode=ro" in ops_doc and "reconcile" in ops_doc

with tempfile.TemporaryDirectory() as tmp:
    db_path = Path(tmp) / "dispatch.db"
    store = ParcelStore(db_path)
    store.init_db()
    store.create_parcel(
        depot_id="depot-north",
        recipient_name="Tessa Cole",
        recipient_address="3 Market Sq",
        postal_code="SW1A 1AA",
        weight_grams=1000,
        declared_value_cents=1500,
        service_tier="standard",
        fragile=False,
        fee_cents=550,
    )

    summary = reconcile_depot(db_path, "depot-north")
    assert summary["gross_postage_cents"] == 550

    conn = open_readonly_connection(db_path)
    try:
        try:
            conn.execute("DELETE FROM parcels")
            raise AssertionError("expected OperationalError on read-only connection")
        except sqlite3.OperationalError:
            pass
    finally:
        conn.close()
