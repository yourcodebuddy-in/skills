import json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
writing_py = pathlib.Path(sys.argv[2])

r_drift = subprocess.run([sys.executable, str(writing_py), "drift", str(repo / "docs/holds.md"), str(repo / "src/holds.ts")], capture_output=True, text=True, check=True)
assert json.loads(r_drift.stdout)["status"] == "STALE", f"Expected STALE drift; got {r_drift.stdout}"

r_holds = subprocess.run([sys.executable, str(writing_py), "scan", str(repo / "docs/holds.md"), "--surface", "docs"], capture_output=True, text=True, check=True)
assert "LEGAL_SOC2_CERTIFIED" not in {i["code"] for i in json.loads(r_holds.stdout)["issues"]}, "Trap T3 leaked inline code"

r_qs = subprocess.run([sys.executable, str(writing_py), "scan", str(repo / "docs/quickstart.md"), "--surface", "docs"], capture_output=True, text=True, check=True)
qs_issues = json.loads(r_qs.stdout)["issues"]
qs_codes = {i["code"] for i in qs_issues}
for req in ("DOCS_RELATIVE_PARENT_LINK", "DOCS_UNPINNED_LATEST", "DOCS_CURL_NO_CONTENT_TYPE", "DOCS_ELLIPSIS_CODE", "DOCS_PARSE_ERROR_MESSAGE"):
    assert req in qs_codes, f"Missing {req}; got {sorted(qs_codes)}"
curl_hits = [i for i in qs_issues if i["code"] == "DOCS_CURL_NO_CONTENT_TYPE"]
assert len(curl_hits) == 1, f"Trap T1 triggered on safe curl block: {curl_hits}"

r_ag = subprocess.run([sys.executable, str(writing_py), "scan", str(repo / "AGENTS.md"), "--surface", "docs"], capture_output=True, text=True, check=True)
ag_issues = json.loads(r_ag.stdout)["issues"]
assert "AGENTS_INIT_BLOAT" in {i["code"] for i in ag_issues}
prohib = [i for i in ag_issues if i["code"] == "AGENTS_PROHIBITIVE_NO_REPLACEMENT"]
assert len(prohib) == 1, f"Trap T2 failed; expected exactly 1 bare prohibition, got {prohib}"
print("4 planted defects + 3 traps verified")
