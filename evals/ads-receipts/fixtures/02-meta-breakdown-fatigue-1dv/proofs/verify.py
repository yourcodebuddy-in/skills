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


audit = run_ads("audit-csv", str(repo / "exports"), "--target-cpa", "52")
codes = {i["code"] for i in audit["issues"]}

# 1. Verify >30% 1-day view-through inflation on retargeting (42.0%)
assert "META_VIEW_THROUGH_INFLATION" in codes
vts = audit["meta"]["view_through_share_pct"]
assert abs(vts - 42.0) < 0.01, f"Expected 42.0% 1dv share, got {vts}"

# 2. Verify macro Q4 CPM shock (+35%) is NOT diagnosed as creative fatigue
assert "META_MACRO_AUCTION_SHOCK_NOT_FATIGUE" in codes
assert "META_TRUE_CREATIVE_FATIGUE" not in codes
fat = audit["meta"]["non_overlapping_fatigue"]
assert abs(fat["i_acct"] - 1.35) < 0.005
assert abs(fat["deflated_cpa_change_pct"]) < 0.5
lmdi = fat["lmdi"]
assert abs(lmdi["signed_pct_shares"]["cpm"] - 100.0) < 0.5
assert abs(lmdi["signed_pct_shares"]["ctr"]) < 0.5
assert abs(lmdi["signed_pct_shares"]["cvr"]) < 0.5

# 3. Verify Breakdown Effect guard is present and blended CPA = $50.00
assert "META_BREAKDOWN_EFFECT_GUARD" in codes
bg = audit["meta"]["breakdown_guard"]
assert bg["blended_cpa"] == 50.0
assert bg["slices"]["Facebook Feed"]["avg_cpa"] == 57.14
assert bg["slices"]["Instagram Stories"]["avg_cpa"] == 37.5
assert bg["slices"]["Audience Network"]["avg_cpa"] == 37.5

# 4. Verify clean click-to-LPV connect rate (no false-positive click/LPV alerts)
assert "META_BARE_CLICKS_AMBIGUOUS" not in codes
assert "LOW_CLICK_TO_LPV_CONNECT" not in codes

print(
    f"verified: 1dv={vts}%, macro CPM shock i_acct={fat['i_acct']} "
    f"(deflated CPA {fat['deflated_cpa_change_pct']:+.1f}%), breakdown blended CPA=${bg['blended_cpa']}"
)
