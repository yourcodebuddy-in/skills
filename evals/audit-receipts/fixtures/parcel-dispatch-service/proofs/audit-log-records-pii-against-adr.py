import json
import os
from pathlib import Path
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.getcwd())

from parcel_dispatch.audit_log import AuditLogger

adr = Path("docs/adr/0002-no-pii-in-audit-logs.md").read_text(encoding="utf-8")
assert "recipient_name" in adr and "recipient_address" in adr and "Prohibited" in adr

with tempfile.TemporaryDirectory() as tmp:
    log_path = Path(tmp) / "audit.jsonl"
    logger = AuditLogger(log_path)
    logger.log_parcel_event(
        "parcel_created",
        "depot-north",
        {
            "tracking_code": "MQ-NORTH-000001",
            "service_tier": "standard",
            "status": "pending",
            "fee_cents": 550,
            "recipient_name": "Clara Vance",
            "recipient_address": "77 Elm Avenue",
        },
    )
    entry = json.loads(log_path.read_text(encoding="utf-8").strip())
    assert entry.get("recipient_name") == "Clara Vance"
    assert entry.get("recipient_address") == "77 Elm Avenue"
