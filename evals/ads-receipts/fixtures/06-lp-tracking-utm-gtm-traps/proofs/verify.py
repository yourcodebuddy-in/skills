import json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
root = next(p for p in pathlib.Path(__file__).resolve().parents if (p / "skills/ads-receipts/scripts/ads.py").is_file())
ads_py = root / "skills/ads-receipts/scripts/ads.py"

def run_ads(*args):
    res = subprocess.run([sys.executable, "-B", str(ads_py), *args], capture_output=True, text=True, check=True)
    return json.loads(res.stdout)

lp = run_ads("scan-lp", str(repo / "site/landing.html"), "--gtm", str(repo / "tracking/gtm-container.json"), "--no-network")
lp_codes = {i["code"] for i in lp["issues"]}
for expected in (
    "CLICK_ID_STRIPPED_REDIRECT",
    "DUPLICATE_META_PIXEL_INIT",
    "FBQ_STUB_NO_FBEVENTS",
    "FORM_CLICK_CONVERSION_ANTIPATTERN",
    "GTM_DUPLICATE_CONVERSION_TAG",
    "GTM_MISSING_CONVERSION_LINKER",
    "GTM_PAUSED_TAGS_EXCLUDED",
):
    assert expected in lp_codes, f"Missing {expected} in {lp_codes}"
assert lp["gtm"]["paused_tag_count"] == 2
assert lp["gtm"]["has_conversion_linker"] is False

shop = run_ads("scan-lp", str(repo / "site/shopify-checkout.html"), "--no-network")
shop_codes = {i["code"] for i in shop["issues"]}
assert shop["is_shopify"] is True
assert shop["summary"]["blockers"] == 0 and shop["summary"]["high"] == 0
assert "SHOPIFY_WEB_PIXELS_SANDBOX" in shop_codes

lint = run_ads("lint-copy", str(repo / "campaigns/ads.json"))
lint_codes = {i["code"] for i in lint["issues"]}
for expected in ("UTM_META_SITE_SOURCE_NAME", "UTM_GA4_PAID_SHOPPING_HIJACK", "URL_DOUBLE_QUESTION_MARK"):
    assert expected in lint_codes, f"Missing {expected} in {lint_codes}"
meta_chan = next(u for u in lint["url_channels"] if "summer_shop_promo" in u["url"])
assert meta_chan["ga4_channel"] == "Paid Shopping", meta_chan

print("5 planted defects + 2 clean traps verified via ads.py")
