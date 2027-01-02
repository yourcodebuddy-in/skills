import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.getcwd())

from parcel_dispatch.config import ServiceConfig
from parcel_dispatch.server import DispatchApp

readme = Path("README.md").read_text(encoding="utf-8")
ops = Path("docs/OPERATIONS.md").read_text(encoding="utf-8")
assert "rate_limit_per_minute" in readme and "429 Too Many Requests" in readme
assert "rate_limit_per_minute" in ops and "429" in ops

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    config = ServiceConfig(
        db_path=root / "dispatch.db",
        spool_dir=root / "spool",
        audit_log_path=root / "audit.jsonl",
        rate_limit_per_minute=2,
        webhook_secret="whsec_proof",
        depot_tokens={"depot-north": "tok-north"},
    )
    app = DispatchApp(config)
    app.store.init_db()

    statuses = [
        app.handle("GET", "/parcels", {"Authorization": "Bearer tok-north"})[0]
        for _ in range(10)
    ]
    assert all(code == 200 for code in statuses), f"expected all 200, got {statuses}"
    assert 429 not in statuses
