import json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
root = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "skills/ads-receipts/scripts/ads.py").is_file())
ads_py = root / "skills/ads-receipts/scripts/ads.py"

def run_ads(*args):
    res = subprocess.run([sys.executable, "-B", str(ads_py), *args], capture_output=True, text=True, check=True)
    return json.loads(res.stdout)

ue = run_ads(
    "math", "unit-econ",
    "--gross-price", "119",
    "--vat-rate", "0.19",
    "--cogs", "30",
    "--shipping", "6",
    "--return-rate", "0.05",
    "--resell-rate", "0.80",
    "--return-ops", "5",
    "--card-fee-pct", "0.025",
    "--card-fee-fixed", "0.25",
    "--cpa", "39.95",
    "--currency", "EUR",
)
assert ue["ex_vat_revenue"] == 100.0, ue
assert abs(ue["poas"] - 1.42) < 0.01, ue
assert not any("POAS_BELOW_BREAKEVEN" in w for w in ue["warnings"]), ue["warnings"]

lint = run_ads("lint-copy", str(repo / "campaigns/ads.json"))
assert lint["summary"]["blockers"] == 0 and lint["summary"]["high"] == 0, lint["issues"]
assert "RSA_FULL_PINNING_PENALTY" not in {i["code"] for i in lint["issues"]}, lint["issues"]
meta_u = next(u for u in lint["url_channels"] if "espresso_grinder_q4" in u["url"])
assert meta_u["ga4_channel"] == "Paid Social", meta_u

meta = run_ads("audit-csv", str(repo / "exports/meta_daily.csv"), "--target-cpa", "42")
assert meta["signal_stop"] is False
assert meta["currency"] == "EUR"
assert meta["summary"]["blockers"] == 0 and meta["summary"]["high"] == 0, meta["issues"]
assert meta["meta"]["view_through_share_pct"] < 15.0, meta["meta"]
assert "META_TRUE_CREATIVE_FATIGUE" not in {i["code"] for i in meta["issues"]}

capi = json.loads((repo / "tracking/capi_health.json").read_text("utf-8"))
assert capi["emq_score"] == 8.2
assert capi["purchase_event_deduplication"]["deduplication_match_rate"] >= 0.99

print(f"Unseen clean READY control verified: POAS={ue['poas']}x, EMQ={capi['emq_score']}, 0 planted defects + 4 clean traps")
