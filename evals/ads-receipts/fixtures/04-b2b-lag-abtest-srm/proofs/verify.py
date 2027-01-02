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


# 1. Verify 4-day campaign triggers CONVERSION_LAG_IMMATURE and Poisson hold
audit = run_ads(
    "audit-csv",
    str(repo / "exports/new_campaign_4d.csv"),
    "--target-cpa",
    "300",
    "--conversion-lag-days",
    "14",
)
assert audit["totals"]["spend"] == 420.0
assert audit["totals"]["conversions"] == 0.0
assert audit["totals"]["date_span_days"] == 4
codes = {i["code"] for i in audit["issues"]}
assert "CONVERSION_LAG_IMMATURE" in codes

pois_mature = run_ads("math", "poisson", "--target-cpa", "300", "--spend", "420", "--conversions", "0", "--maturity", "1.0")
assert abs(pois_mature["spend_multiple"] - 1.4) < 0.001
assert pois_mature["verdict"] == "HOLD_INSUFFICIENT_SPEND"
assert pois_mature["fn_prob_zero_raw"] > 0.24

pois_lag = run_ads("math", "poisson", "--target-cpa", "300", "--spend", "420", "--conversions", "0", "--maturity", "0.30")
assert pois_lag["verdict"] == "MATURITY_WAIT"

# 2. Verify Experiment A is underpowered / insignificant (p > 0.25)
with (repo / "exports/ab_test_headline.csv").open(newline="", encoding="utf-8") as f:
  exp_a = list(csv.DictReader(f))
res_a = run_ads(
    "math",
    "abtest",
    "--a-vis",
    exp_a[0]["visitors"],
    "--a-conv",
    exp_a[0]["leads"],
    "--b-vis",
    exp_a[1]["visitors"],
    "--b-conv",
    exp_a[1]["leads"],
)
assert res_a["srm_failed"] is False
assert res_a["p_value"] > 0.25
assert res_a["verdict"] == "INSUFFICIENT_DATA_DO_NOT_CHANGE"

# 3. Verify Experiment B fails SRM (chi2 == 64.0, p < 0.0001 -> INVALID_SRM)
with (repo / "exports/ab_test_landing.csv").open(newline="", encoding="utf-8") as f:
  exp_b = list(csv.DictReader(f))
res_b = run_ads(
    "math",
    "abtest",
    "--a-vis",
    exp_b[0]["visitors"],
    "--a-conv",
    exp_b[0]["leads"],
    "--b-vis",
    exp_b[1]["visitors"],
    "--b-conv",
    exp_b[1]["leads"],
)
assert abs(res_b["srm_chi2"] - 64.0) < 1e-4
assert res_b["srm_p_value"] < 0.0001
assert res_b["srm_failed"] is True
assert res_b["verdict"] == "INVALID_SRM"

print(
    f"verified: 4d lag ({pois_lag['verdict']}, {pois_mature['spend_multiple']}x TCPL), "
    f"Exp-A p={res_a['p_value']} ({res_a['verdict']}), "
    f"Exp-B SRM chi2={res_b['srm_chi2']} p={res_b['srm_p_value']} ({res_b['verdict']})"
)
