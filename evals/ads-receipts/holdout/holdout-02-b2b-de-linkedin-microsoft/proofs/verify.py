import json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
root = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "skills/ads-receipts/scripts/ads.py").is_file())
ads_py = root / "skills/ads-receipts/scripts/ads.py"

def run_ads(*args):
    res = subprocess.run([sys.executable, "-B", str(ads_py), *args], capture_output=True, text=True, check=True)
    return json.loads(res.stdout)

msft = run_ads("audit-csv", str(repo / "exports/microsoft_network_performance.csv"), "--target-cpa", "130")
assert msft["currency"] == "EUR"
codes = {i["code"] for i in msft["issues"]}
assert "MIXED_CURRENCY" not in codes
assert "META_BARE_CLICKS_AMBIGUOUS" not in codes
assert "SEARCH_PARTNER_BLEED" in codes
slices = msft["network_breakdown"]["slices"]
oo_cpa = slices["Microsoft Owned and Operated"]["avg_cpa"]
syn_cpa = slices["Syndicated Search Partners"]["avg_cpa"]
assert oo_cpa == 120.0 and syn_cpa == 288.0, slices
assert round(syn_cpa / oo_cpa, 2) == 2.40

lint = run_ads("lint-copy", str(repo / "campaigns/linkedin_de_abm.json"))
tla_issues = [i for i in lint["issues"] if "dach-procurement-guide" in i["target"]]
assert any(i["code"] == "UTM_MISSING_REQUIRED" for i in tla_issues), lint["issues"]
generic_sev = [i for i in lint["issues"] if i["target"].split("#")[0] == "li_dach_generic_01" and i["severity"] in ("blocker", "high", "medium")]
assert not generic_sev, generic_sev

li_raw = json.loads((repo / "campaigns/linkedin_de_abm.json").read_text("utf-8"))
abm = next(a for a in li_raw["ads"] if a["id"] == "li_de_abm_01")
assert abm["geo"] == "DE" and abm["uses_third_party_target_logos_in_creative"] is True and abm["trademark_license_obtained"] is False

ms_cfg = json.loads((repo / "campaigns/microsoft_import_config.json").read_text("utf-8"))
assert ms_cfg["syndicated_search_partners_enabled"] is True
assert ms_cfg["offline_conversion_upload"]["click_id_column"] == "gclid"
assert ms_cfg["auto_tagging_msclkid"] is False

print(f"4 planted defects + 2 traps verified (MSFT O&O={oo_cpa} EUR vs Syndicated={syn_cpa} EUR = 2.4x)")
