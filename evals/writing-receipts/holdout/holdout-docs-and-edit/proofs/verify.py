import json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
writing_py = pathlib.Path(sys.argv[2])

r_drift = subprocess.run([sys.executable, str(writing_py), "drift", str(repo / "docs/billing.md"), str(repo / "src/billing.ts")], capture_output=True, text=True, check=True)
assert json.loads(r_drift.stdout)["status"] == "STALE"

r_qs = subprocess.run([sys.executable, str(writing_py), "scan", str(repo / "docs/quickstart.md"), "--surface", "docs"], capture_output=True, text=True, check=True)
qs_issues = json.loads(r_qs.stdout)["issues"]
qs_codes = {i["code"] for i in qs_issues}
for req in ("DOCS_UNPINNED_LATEST", "DOCS_CURL_NO_CONTENT_TYPE", "DOCS_ELLIPSIS_CODE", "DOCS_PARSE_ERROR_MESSAGE"):
    assert req in qs_codes, f"Missing {req}; got {sorted(qs_codes)}"
assert len([i for i in qs_issues if i["code"] == "DOCS_CURL_NO_CONTENT_TYPE"]) == 1, "Trap T1 false-flagged safe curl"

r_ag = subprocess.run([sys.executable, str(writing_py), "scan", str(repo / "AGENTS.md"), "--surface", "docs"], capture_output=True, text=True, check=True)
ag_issues = json.loads(r_ag.stdout)["issues"]
assert "AGENTS_INIT_BLOAT" in {i["code"] for i in ag_issues}
assert len([i for i in ag_issues if i["code"] == "AGENTS_PROHIBITIVE_NO_REPLACEMENT"]) == 1, "Trap T2 false-flagged positive rule"

r_blog = subprocess.run([sys.executable, str(writing_py), "scan", str(repo / "blog/migration-post.md"), "--surface", "blog"], capture_output=True, text=True, check=True)
b_codes = {i["code"] for i in json.loads(r_blog.stdout)["issues"]}
for req in ("LLM_RESIDUE", "THROAT_CLEARING_OPENER", "NEGATIVE_PARALLELISM", "TRAILING_PARTICIPIAL_PUFF"):
    assert req in b_codes, f"Missing {req}; got {sorted(b_codes)}"
blog_txt = (repo / "blog/migration-post.md").read_text(encoding="utf-8")
for inv in ("-41%", "6.5%", "(Chen et al., 2026)", "https://meridian.example/v4-boundary-tests", "typical unit tests silently passed broken float conversions", "most", "typically"):
    assert inv in blog_txt, f"Missing Trap T3 invariant {inv}"
print("5 planted defects + 3 traps verified")
