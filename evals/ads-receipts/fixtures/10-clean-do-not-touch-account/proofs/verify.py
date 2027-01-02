import csv, json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
root = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "skills/ads-receipts/scripts/ads.py").is_file())
ads_py = root / "skills/ads-receipts/scripts/ads.py"

def run_ads(*args):
    res = subprocess.run([sys.executable, "-B", str(ads_py), *args], capture_output=True, text=True, check=True)
    return json.loads(res.stdout)

gads = run_ads(
    "audit-csv",
    str(repo / "exports/campaigns.csv"),
    str(repo / "exports/search_terms.csv"),
    "--backend-conv", "141",
    "--backend-rev", "70600",
    "--target-cpa", "110",
)
assert gads["signal_stop"] is False
assert gads["currency"] == "USD"
assert gads["summary"]["blockers"] == 0 and gads["summary"]["high"] == 0, gads["issues"]
assert abs(gads["hidden_search_terms"]["hidden_share_pct"] - 14.0) < 0.2, gads["hidden_search_terms"]

meta = run_ads("audit-csv", str(repo / "exports/meta_retargeting.csv"), "--target-cpa", "110")
assert meta["signal_stop"] is False
assert meta["currency"] == "USD"
assert meta["summary"]["blockers"] == 0 and meta["summary"]["high"] == 0, meta["issues"]
assert meta["meta"]["view_through_share_pct"] < 15.0, meta["meta"]
assert "META_TRUE_CREATIVE_FATIGUE" not in {i["code"] for i in meta["issues"]}

shop = run_ads("scan-lp", str(repo / "site/checkout.html"), "--no-network")
assert shop["is_shopify"] is True
assert shop["summary"]["blockers"] == 0 and shop["summary"]["high"] == 0, shop["issues"]
assert "SHOPIFY_WEB_PIXELS_SANDBOX" in {i["code"] for i in shop["issues"]}

lint = run_ads("lint-copy", str(repo / "campaigns/ads.json"))
assert lint["summary"]["blockers"] == 0 and lint["summary"]["high"] == 0, lint["issues"]
meta_u = next(u for u in lint["url_channels"] if "retargeting_q3" in u["url"])
assert meta_u["ga4_channel"] == "Paid Social", meta_u

pois = run_ads("math", "poisson", "--target-cpa", "110", "--spend", "68", "--conversions", "0")
assert pois["verdict"] == "HOLD_INSUFFICIENT_SPEND", pois
assert pois["fn_prob_zero_raw"] > 0.50, pois

consent = json.loads((repo / "tracking/consent_signoff.json").read_text("utf-8"))
assert consent["consent_mode_v2"]["observed_unconsented_gcs"] == "G100"
assert "Data Protection Officer (DPO)" in consent["approved_by"]

with (repo / "exports/auction_insights_brand.csv").open("r", encoding="utf-8") as fh:
    competitors = [r for r in csv.DictReader(fh) if r["Display URL Domain"] != "keystoneledger.example"]
assert len(competitors) == 3

print("Clean READY control verified: 0 planted defects + 5 clean traps confirmed via ads.py")
