import csv
import json
import pathlib
import subprocess
import sys

repo = pathlib.Path(sys.argv[1]).resolve()
ads_py = pathlib.Path(__file__).resolve().parents[5] / "skills/ads-receipts/scripts/ads.py"


def run_ads(*args):
  proc = subprocess.run(
      [sys.executable, "-B", str(ads_py), *args],
      capture_output=True,
      text=True,
      check=True,
  )
  return json.loads(proc.stdout)


# 1. Independently verify Shopify backend orders vs Meta campaign totals
with (repo / "exports/shopify_orders.csv").open(newline="", encoding="utf-8") as f:
  orders = list(csv.DictReader(f))
backend_orders = len(orders)
backend_rev = sum(float(r["gross_revenue_usd"]) for r in orders)
both_fired = sum(1 for r in orders if r["pixel_event_id"] and r["capi_event_id"])
mismatched = sum(
    1
    for r in orders
    if r["pixel_event_id"] and r["capi_event_id"] and r["pixel_event_id"] != r["capi_event_id"]
)
capi_only = sum(1 for r in orders if not r["pixel_event_id"] and r["capi_event_id"])
assert backend_orders == 240, f"Expected 240 orders, got {backend_orders}"
assert abs(backend_rev - 24000.0) < 1e-6, f"Expected $24,000 backend rev, got {backend_rev}"
assert both_fired == 212 and mismatched == 212 and capi_only == 28
assert both_fired * 2 + capi_only == 452

diag = json.loads((repo / "exports/events_diagnostics.json").read_text(encoding="utf-8"))
assert diag["deduplication"]["dedup_match_rate"] == 0.0
assert diag["deduplication"]["combined_events_processed"] == 452

# 2. Verify ads.py audit-csv catches SIGNAL_STOP_DOUBLE_COUNT
audit = run_ads(
    "audit-csv",
    str(repo / "exports/campaigns.csv"),
    "--backend-conv",
    str(backend_orders),
    "--backend-rev",
    str(backend_rev),
)
assert audit["signal_stop"] is True
assert audit["totals"]["spend"] == 15000.0
assert audit["totals"]["conversions"] == 452.0
assert audit["totals"]["conv_value"] == 45200.0
assert abs(audit["reconciliation"]["conv_ratio"] - 1.883) < 0.002
codes = {i["code"] for i in audit["issues"]}
assert "SIGNAL_STOP_DOUBLE_COUNT" in codes

# 3. Verify ads.py math unit-econ proves true CM / POAS is deeply negative
true_cpa = 15000.0 / backend_orders
econ = run_ads(
    "math",
    "unit-econ",
    "--gross-price",
    "100",
    "--cogs",
    "34",
    "--shipping",
    "9.5",
    "--return-rate",
    "0.12",
    "--resell-rate",
    "0.8",
    "--return-ops",
    "11",
    "--card-fee-pct",
    "0.029",
    "--card-fee-fixed",
    "0.30",
    "--support-cost",
    "1.5",
    "--support-ret-cost",
    "3.0",
    "--cpa",
    str(true_cpa),
    "--currency",
    "USD",
)
assert abs(econ["contribution_margin"] - 41.384) < 0.01
assert econ["poas"] < 0.70 and econ["net_profit_per_order"] < -20.0
assert any("POAS_BELOW_BREAKEVEN" in w for w in econ["warnings"])
assert econ["be_roas_platform"] > 2.40

# Confirm trap: platform-reported ROAS looks > break-even (3.01x vs 2.42x)
platform_roas = 45200.0 / 15000.0
assert platform_roas > 3.0 and platform_roas > econ["be_roas_platform"]

print(
    f"verified: SIGNAL_STOP_DOUBLE_COUNT ({audit['reconciliation']['conv_ratio']}x), "
    f"true CPA=${true_cpa:.2f} vs max_cpa=${econ['max_cpa']:.2f}, POAS={econ['poas']}x"
)
