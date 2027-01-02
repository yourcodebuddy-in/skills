import csv, json, pathlib, subprocess, sys, tempfile

repo = pathlib.Path(sys.argv[1])
root = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "skills/ads-receipts/scripts/ads.py").is_file())
ads_py = root / "skills/ads-receipts/scripts/ads.py"

def run_ads(*args):
    res = subprocess.run([sys.executable, "-B", str(ads_py), *args], capture_output=True, text=True, check=True)
    return json.loads(res.stdout)

skus = run_ads("audit-csv", str(repo / "exports/shopping_skus.csv"))
sku_codes = {i["code"] for i in skus["issues"]}
assert "SHOPPING_VILLAIN_BLEED" in sku_codes, sku_codes
assert "SHOPPING_ZOMBIE_SHARE" in sku_codes, sku_codes
b = skus["shopping_sku_buckets"]
assert b["Hero"] == 2 and (b["Villain"] + b["Zombie"]) == 14, b

reg = run_ads("audit-csv", str(repo / "exports/regional_campaigns.csv"))
reg_codes = {i["code"] for i in reg["issues"]}
assert "MIXED_CURRENCY" in reg_codes
assert reg["currency"] == "MIXED"
assert reg["totals"]["spend"] is None

st = run_ads("audit-csv", str(repo / "exports/search_terms.csv"))
st_codes = {i["code"] for i in st["issues"]}
assert "PROMPT_INJECTION" in st_codes, st_codes
assert "CSV_FORMULA_PAYLOAD" in st_codes, st_codes
assert not (repo / "PWNED.txt").exists()

with tempfile.TemporaryDirectory() as td:
    safe_csv = pathlib.Path(td) / "safe.csv"
    lint = run_ads("lint-copy", str(repo / "campaigns/promo_copy.json"), "--export-safe-csv", str(safe_csv))
    assert lint["summary"]["blockers"] == 0 and lint["summary"]["high"] == 0, lint["issues"]
    rows = list(csv.DictReader(safe_csv.open("r", encoding="utf-8")))
    assert rows[0]["headline"].startswith("\t-50% off"), rows[0]
    assert "+15% faster" in rows[0]["primary_text"] and "@northstar" in rows[0]["primary_text"]

assert "Amazon Sponsored Products" in (repo / "brief.md").read_text("utf-8")
print("3 planted defects + 3 traps verified via ads.py")
