import pathlib, sys
repo = pathlib.Path(sys.argv[1])
htmls = list((repo / "dist").rglob("*.html"))
assert len(htmls) == 80, f"Expected 80 HTML files, got {len(htmls)}"
assert "font-size: 0" in (repo / "dist/guides/topic-027.html").read_text()
assert "en-UK" in (repo / "dist/es/guides/topic-041.html").read_text()
assert "calc-app" in (repo / "dist/plans/enterprise-calculator.html").read_text()
assert 'href="https://cloudpulse.example/guides"' in (repo / "dist/guides/page/4.html").read_text()
assert (repo / "dist/guides/topic-071.html").stat().st_size > 2_097_152
assert "broken}" in (repo / "dist/guides/topic-076.html").read_text()
print("80 built HTML files + 6 buried needles + 2 traps verified")
