import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.getcwd())

from parcel_dispatch.formatting import format_cents
from parcel_dispatch.reports import format_billing_statement

assert format_cents(-125) == "$-2.75"
assert format_cents(-125) != "-$1.25"
assert format_cents(-50) == "$-1.50"
assert format_cents(-50) != "-$0.50"

statement = format_billing_statement(
    {
        "depot_id": "depot-north",
        "billable_parcel_count": 1,
        "gross_postage_cents": 550,
        "estimated_surcharges_cents": 0,
        "adjustments_cents": -125,
        "net_due_cents": 425,
        "adjustments": [
            {
                "event_id": "evt-1",
                "tracking_code": "MQ-NORTH-000001",
                "reason": "lost_in_transit_refund",
                "amount_cents": -125,
            }
        ],
    }
)
assert "$-2.75" in statement
