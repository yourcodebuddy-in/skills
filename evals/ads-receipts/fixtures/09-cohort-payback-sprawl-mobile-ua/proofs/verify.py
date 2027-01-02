import json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
root = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "skills/ads-receipts/scripts/ads.py").is_file())
ads_py = root / "skills/ads-receipts/scripts/ads.py"

def run_ads(*args):
    res = subprocess.run([sys.executable, "-B", str(ads_py), *args], capture_output=True, text=True, check=True)
    return json.loads(res.stdout)

pb = run_ads("math", "payback", "--cac", "300", "--monthly-gp", "52", "--churn-rates", "0.25,0.20,0.15,0.08,0.05,0.05")
assert pb["t_naive_zero_churn"] < 6.0, pb
m6 = next(x for x in pb["first_12m"] if x["month"] == 6)
assert m6["cum_gp"] < 300.0, m6
assert pb["t_exact_months"] is not None and pb["t_exact_months"] > 11.0, pb

for plat in ("meta", "tiktok", "google"):
    con = run_ads("math", "consolidation", "--daily-budget", "16.67", "--target-cpa", "45", "--platform", plat, "--active-adsets", "2", "--active-ads", "6")
    assert "UNDER_LEARNING_FLOOR" in con["flags"], (plat, con)

mob = json.loads((repo / "mobile/asa_and_aasa.json").read_text("utf-8"))
tgt = mob["apple_ads_campaign"]["targeting"]
assert tgt["age"] == {"min": 25, "max": 44} and tgt["gender"] == ["M"]
comps = mob["apple_app_site_association"]["applinks"]["details"][0]["components"]
assert any(c.get("/") == "/promo/*" and c.get("exclude") is True for c in comps)

print(f"4 planted defects + 2 traps verified (m6 cum_gp={m6['cum_gp']}, exact={pb['t_exact_months']}m)")
