import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.getcwd())

from parcel_dispatch.pricing import calculate_postage_cents

readme = Path("README.md").read_text(encoding="utf-8")
assert "rounded up to the next whole kg" in readme

actual_standard = calculate_postage_cents(1500, "standard", "SW1A 1AA")
expected_standard = 550 + 150
assert actual_standard == 550 and actual_standard != expected_standard

actual_express = calculate_postage_cents(2400, "express", "SW1A 1AA")
expected_express = 1100 + 2 * 280
assert actual_express == 1380 and actual_express != expected_express
