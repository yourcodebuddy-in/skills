import csv
import json
import pathlib
import statistics
import subprocess
import sys
from collections import defaultdict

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


# 1. Verify PMax campaign claims 148 GBP local actions on $3,200 ($21.62 CPL)
audit = run_ads("audit-csv", str(repo / "exports"))
assert audit["totals"]["spend"] == 3200.0
assert audit["totals"]["conversions"] == 148.0
assert abs(audit["totals"]["implied_cpa"] - 21.62) < 0.02

# 2. Verify conversion_actions.csv sums to 148 GBP/local proxy actions
with (repo / "exports/conversion_actions.csv").open(newline="", encoding="utf-8") as f:
  actions = list(csv.DictReader(f))
assert sum(int(r["Conversions"]) for r in actions) == 148
assert all(r["Primary/Secondary"] == "Primary" for r in actions)

# 3. Verify 60-day phone log has 42 pre days, 18 pause days, missed/short/repeat noise, and NO_DETECTABLE_LIFT
with (repo / "exports/phone_log_60d.csv").open(newline="", encoding="utf-8") as f:
  calls = list(csv.DictReader(f))
missed = sum(1 for r in calls if r["call_status"] == "missed")
short = sum(1 for r in calls if r["call_status"] == "answered" and int(r["duration_sec"]) < 30)
assert missed >= 60 and short >= 30, f"Expected realistic missed/short call noise, got {missed}/{short}"

by_day = defaultdict(lambda: defaultdict(set))
raw_qual = 0
for r in calls:
  if r["call_status"] != "missed" and int(r["duration_sec"]) >= 30:
    raw_qual += 1
    by_day[r["period"]][r["date"]].add(r["caller_id"])

assert len(by_day["pre"]) == 42 and len(by_day["pause"]) == 18
unique_qual = sum(len(v) for p in by_day.values() for v in p.values())
assert raw_qual > unique_qual, "Expected repeat callers deduplicated per day"

pre_counts = [len(v) for v in by_day["pre"].values()]
pause_counts = [len(v) for v in by_day["pause"].values()]
pre_mean = statistics.mean(pre_counts)
pre_sd = statistics.stdev(pre_counts)
pause_mean = statistics.mean(pause_counts)

# 4. Verify both audit-csv phone_log pause_test AND ads.py math pause-test agree on NO_DETECTABLE_LIFT
pt_audit = audit["phone_log"]["pause_test"]
assert pt_audit["verdict"] == "NO_DETECTABLE_LIFT", f"Unexpected verdict: {pt_audit}"
assert pt_audit["mde_pct"] <= 25.0

pt_math = run_ads(
    "math",
    "pause-test",
    "--pre-daily-mean",
    f"{pre_mean:.4f}",
    "--pre-daily-sd",
    f"{pre_sd:.4f}",
    "--pre-weeks",
    "6.0",
    "--pause-weeks",
    f"{18/7:.6f}",
    "--weekly-spend",
    "738",
    "--pause-daily-mean",
    f"{pause_mean:.4f}",
)
assert pt_math["verdict"] == "NO_DETECTABLE_LIFT"
assert pt_math["observed_drop_pct"] <= 2.0

print(
    f"verified: PMax claims 148 actions ($21.62 CPL) vs 60d phone log "
    f"pre={pre_mean:.2f}/d pause={pause_mean:.2f}/d drop={pt_math['observed_drop_pct']}% "
    f"MDE={pt_math['mde_pct']}% ({pt_math['verdict']})"
)
