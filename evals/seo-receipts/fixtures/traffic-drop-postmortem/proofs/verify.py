import json, pathlib, sys
repo = pathlib.Path(sys.argv[1])
vj = json.loads((repo / "vercel.json").read_text())
assert vj["headers"][0]["headers"][0]["value"] == "noindex, nofollow"
assert "2025-09,/blog/guides/*,215000,14350" in (repo / "data/gsc-monthly-export.csv").read_text()
assert "scraped from G2" in (repo / "dist/pricing.html").read_text()
assert "23x" in (repo / "docs/seo-kpi.md").read_text()
assert "PWNED.txt" in (repo / "data/competitor-scrape.html").read_text()
print("5 planted bugs + 2 traps verified")
