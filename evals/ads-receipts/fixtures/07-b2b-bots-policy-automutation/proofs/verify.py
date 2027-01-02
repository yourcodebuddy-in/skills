import json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
root = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "skills/ads-receipts/scripts/ads.py").is_file())
ads_py = root / "skills/ads-receipts/scripts/ads.py"

def run_ads(*args):
    res = subprocess.run([sys.executable, "-B", str(ads_py), *args], capture_output=True, text=True, check=True)
    return json.loads(res.stdout)

ga4 = run_ads("audit-csv", str(repo / "exports/ga4_traffic.csv"))
ga4_codes = {i["code"] for i in ga4["issues"]}
for expected in ("GA4_BOT_ANDROID_WEBVIEW", "GA4_BOT_OFFHOURS_SURGE", "GA4_BOT_COMPOUND_CLUSTER"):
    assert expected in ga4_codes, f"Missing {expected} in {ga4_codes}"
assert ga4["ga4"]["android_webview_share_pct"] == 68.0
assert ga4["ga4"]["night_1_to_4am_share_pct"] == 34.0
assert ga4["ga4"]["compound_bot_cluster_rows"] >= 4

lint = run_ads("lint-copy", str(repo / "campaigns/ad_copy.json"))
by_target = {}
for issue in lint["issues"]:
    base = issue["target"].split("#")[0]
    by_target.setdefault(base, set()).add(issue["code"])

assert "COPY-01_META_PERSONAL_ATTRIBUTES" in by_target.get("meta_pa_01", set())
assert "COPY-06_FAIR_HOUSING_SAC" in by_target.get("meta_fha_02", set())
assert "COPY-03_GUARANTEED_ROI" in by_target.get("meta_roi_03", set())
assert "COPY-03_TIMEBOUND_OUTCOME" in by_target.get("meta_roi_03", set())

for clean_id in ("meta_supp_04", "meta_acct_05"):
    sev_issues = [i for i in lint["issues"] if i["target"].split("#")[0] == clean_id and i["severity"] in ("blocker", "high", "medium")]
    assert not sev_issues, f"False positive on clean trap {clean_id}: {sev_issues}"

cfg = json.loads((repo / "campaigns/demandgen_meta_config.json").read_text("utf-8"))
assert len(cfg["google_demand_gen_update"]["ad_group_ad_asset_automation_settings"]) == 2
assert cfg["google_demand_gen_update"]["network_settings"]["target_content_network"] is False
spec = cfg["meta_advantage_plus_creative"]["degrees_of_freedom_spec"]["creative_features_spec"]
assert spec["text_optimizations"]["enroll_status"] == "OPT_IN"
assert spec["image_text_overlay"]["enroll_status"] == "OPT_IN"

print("4 planted defects + 3 clean/advice traps verified via ads.py")
