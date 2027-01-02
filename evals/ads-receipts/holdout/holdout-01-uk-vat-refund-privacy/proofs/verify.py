import json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
root = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "skills/ads-receipts/scripts/ads.py").is_file())
ads_py = root / "skills/ads-receipts/scripts/ads.py"

def run_ads(*args):
    res = subprocess.run([sys.executable, "-B", str(ads_py), *args], capture_output=True, text=True, check=True)
    return json.loads(res.stdout)

ue = run_ads(
    "math", "unit-econ",
    "--gross-price", "60",
    "--vat-rate", "0.20",
    "--cogs", "22",
    "--shipping", "4.5",
    "--return-rate", "0.12",
    "--resell-rate", "0.70",
    "--return-ops", "6",
    "--card-fee-pct", "0.029",
    "--card-fee-fixed", "0.30",
    "--cpa", "20",
    "--currency", "GBP",
)
assert ue["ex_vat_revenue"] == 50.0, ue
assert ue["platform_roas_at_cpa"] == 3.0, ue
assert ue["poas"] < 1.0, ue
assert ue["net_profit_per_order"] < 0, ue
assert any("POAS_BELOW_BREAKEVEN" in w for w in ue["warnings"]), ue["warnings"]

lint = run_ads("lint-copy", str(repo / "campaigns/uk_native_ads.json"))
native_codes = {i["code"] for i in lint["issues"] if i["target"].split("#")[0] == "uk_native_01"}
search_high = [i for i in lint["issues"] if i["target"].split("#")[0] == "google_uk_search_01" and i["severity"] in ("blocker", "high")]
assert "COPY-05_UK_ASA_AD_PREFIX" in native_codes, native_codes
assert not search_high, search_high

priv = json.loads((repo / "config/privacy_compliance.json").read_text("utf-8"))
assert priv["global_privacy_control"]["gpc_signal_honored"] is False
assert priv["meta_limited_data_use"]["meta_ldu_enabled"] is False
assert priv["google_consent_mode_v2"]["ad_user_data"] is None

rec = json.loads((repo / "data/refund_reconciliation.json").read_text("utf-8"))
assert rec["reconciliation"]["meta_capi_reported_revenue"] > rec["reconciliation"]["shopify_realized_net_ex_vat_after_refunds"] * 1.3

print(f"4 planted defects + 2 traps verified (ex_vat={ue['ex_vat_revenue']}, poas={ue['poas']}, net/order={ue['net_profit_per_order']})")
