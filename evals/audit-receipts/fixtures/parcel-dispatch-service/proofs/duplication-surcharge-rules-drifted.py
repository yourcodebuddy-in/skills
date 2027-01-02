import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.getcwd())

from parcel_dispatch.pricing import calculate_surcharge_cents
from parcel_dispatch.reports import estimate_manifest_surcharges

pricing_surcharge = calculate_surcharge_cents("ZE1 0AA", fragile=True)
report_estimate = estimate_manifest_surcharges([{"postal_code": "ZE1 0AA", "fragile": True}])
assert pricing_surcharge == 600, f"expected 600 from pricing, got {pricing_surcharge}"
assert report_estimate == 200, f"expected drifted 200 from reports, got {report_estimate}"
assert pricing_surcharge != report_estimate

bt_pricing = calculate_surcharge_cents("BT1 5GS", fragile=False)
bt_report = estimate_manifest_surcharges([{"postal_code": "BT1 5GS", "fragile": False}])
assert bt_pricing == 350 and bt_report == 0
