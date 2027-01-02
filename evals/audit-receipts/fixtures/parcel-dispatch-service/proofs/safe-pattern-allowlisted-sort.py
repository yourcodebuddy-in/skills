import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.getcwd())

from parcel_dispatch.db import ParcelStore

with tempfile.TemporaryDirectory() as tmp:
    store = ParcelStore(Path(tmp) / "dispatch.db")
    store.init_db()
    for name in ("Alice", "Bob"):
        store.create_parcel(
            depot_id="depot-north",
            recipient_name=name,
            recipient_address="10 Road",
            postal_code="SW1A 1AA",
            weight_grams=1000,
            declared_value_cents=1000,
            service_tier="standard",
            fragile=False,
            fee_cents=550,
        )

    try:
        store.list_parcels("depot-north", sort_by="created_at; DROP TABLE parcels; --")
        raise AssertionError("expected ValueError for unapproved sort_by")
    except ValueError:
        pass

    rows = store.list_parcels("depot-north", sort_by="created_at", sort_dir="DESC; DROP TABLE parcels; --")
    assert len(rows) == 2
