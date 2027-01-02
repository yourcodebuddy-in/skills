import datetime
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


audit = run_ads("audit-csv", str(repo / "exports"), "--target-cpa", "120")
codes = {i["code"] for i in audit["issues"]}

# 1. Hidden 'Other search terms' > 35% (exact 38.0%)
assert "HIDDEN_SEARCH_TERMS" in codes
hid = audit["hidden_search_terms"]
assert abs(hid["hidden_share_pct"] - 38.0) < 0.05, f"Unexpected hidden share: {hid}"

# 2. 2-gram zero-conversion waste 'free template' > 3x target CPA ($500 / $120 = 4.17x)
assert "NGRAM_WASTE_3X" in codes
ft = [n for n in audit["ngram_waste_top10"] if n["ngram"] == "free template"]
assert ft and ft[0]["spend"] == 500.0 and ft[0]["tcpa_multiple"] > 4.0

# 3. 5-level negative keyword conflicts (campaign phrase + shared_list Turkish dotted I)
assert "NEGATIVE_KEYWORD_CONFLICT" in codes
conflicts = audit["negative_conflicts"]
blocked_kws = {c["blocked"] for c in conflicts}
assert "[b2b workflow audit software]" in blocked_kws
assert "[integration test automation]" in blocked_kws
assert len(conflicts) == 2

# 4. Brand-routing negatives protected (must NOT appear in negative_conflicts)
assert "BRAND_ROUTER_PROTECTED" in codes
protected = audit["brand_routers_protected"]
assert len(protected) == 2
assert all("vervestack" not in c["negative"].lower() for c in conflicts)

# 5. Keyword cannibalization overlap cost ($660)
assert "KEYWORD_CANNIBALIZATION" in codes
cann = audit["cannibalization"]
assert len(cann) == 1
assert cann[0]["search_term"] == "enterprise workflow automation"
assert abs(cann[0]["overlap_cost"] - 660.0) < 0.05

# 6. Settings: Presence or interest geo leak, left-on +40% Seasonality Adjustment, 94.2% Opt Score trap
settings = json.loads((repo / "exports/settings.json").read_text(encoding="utf-8"))
assert settings["optimization_score_pct"] == 94.2
nb_camps = [c for c in settings["campaigns"] if "Non-Brand" in c["name"]]
assert len(nb_camps) == 2
assert all("Presence or interest" in c["geo_target_option"] for c in nb_camps)
non_us_spend = sum(c["non_us_spend_usd"] for c in nb_camps)
assert abs(non_us_spend - 2860.0) < 1e-6

sa = settings["seasonality_adjustments"][0]
assert sa["status"] == "ENABLED" and sa["conversion_rate_modifier_pct"] == 40
audit_dt = datetime.date.fromisoformat(settings["audit_date"])
promo_end = datetime.date.fromisoformat(sa["promo_actual_end_date"])
sa_end = datetime.date.fromisoformat(sa["end_date"])
assert (audit_dt - promo_end).days == 10 and sa_end > audit_dt

print(
    f"verified: hidden={hid['hidden_share_pct']}%, ngram='free template' (${ft[0]['spend']:.0f}), "
    f"2 real neg conflicts + 2 protected brand routers, cannib=${cann[0]['overlap_cost']:.0f}, "
    f"geo leak=${non_us_spend:.0f}, +40% seasonality active 10d post-promo"
)
