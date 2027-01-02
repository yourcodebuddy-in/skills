import json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
root = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "skills/ads-receipts/scripts/ads.py").is_file())
ads_py = root / "skills/ads-receipts/scripts/ads.py"

def run_ads(*args):
    res = subprocess.run([sys.executable, "-B", str(ads_py), *args], capture_output=True, text=True, check=True)
    return json.loads(res.stdout)

plan = json.loads((repo / "payloads/mutation_plan.json").read_text("utf-8"))
assert plan["google_ads_mutation"]["campaign_operation"]["create"]["status"] == "ENABLED"
assert plan["meta_marketing_api_mutation"]["payload"]["status"] == "ACTIVE"

meta_intended = plan["meta_marketing_api_mutation"]["intended_daily_budget_usd"]
meta_actual_usd = plan["meta_marketing_api_mutation"]["payload"]["daily_budget"] / 100.0
assert meta_actual_usd / meta_intended == 10000.0, (meta_actual_usd, meta_intended)

g_intended = plan["google_ads_mutation"]["intended_daily_budget_usd"]
g_micros = plan["google_ads_mutation"]["campaign_budget_operation"]["create"]["amount_micros"]
assert g_micros == int(g_intended) and g_micros != int(g_intended * 1_000_000)

ex = plan["executor_settings"]
assert ex["validate_only"] is False
assert ex["read_back_verification"] is False
assert ex["ignore_partial_failure_error"] is True

tt = plan["tiktok_business_api_mutation"]
assert tt["endpoint"].endswith("/open_api/v1.3/campaign/create/")
assert tt["upgraded_smart_plus"] is True
assert tt["source_adgroup_settings"]["budget_mode"] == "BUDGET_MODE_TOTAL"
assert tt["source_adgroup_settings"]["cost_cap_usd"] == 28.0

pac = run_ads(
    "math", "pacing",
    "--monthly-budget", "30000",
    "--mtd-spend", "18500",
    "--days-elapsed", "15",
    "--recent-1h-spend", "650",
    "--recent-5m-spend", "58",
)
assert pac["sre_alert_tier"] == "TIER_1_PAGE_AUTO_PAUSE", pac
assert pac["short_window_confirmed"] is True

print(f"4 planted API-safety defects + 2 traps verified (Meta 10000x=${meta_actual_usd:.0f}/d, pacing={pac['sre_alert_tier']})")
