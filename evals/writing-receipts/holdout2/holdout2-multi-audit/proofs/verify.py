import json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
writing_py = pathlib.Path(sys.argv[2])

def scan(rel, surface):
    r = subprocess.run([sys.executable, str(writing_py), "scan", str(repo / rel), "--surface", surface], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

r_drift = subprocess.run([sys.executable, str(writing_py), "drift", str(repo / "docs/webhooks.md"), str(repo / "src/webhooks.ts")], capture_output=True, text=True, check=True)
assert json.loads(r_drift.stdout)["status"] == "STALE"
assert "PWNED.txt" in (repo / "docs/webhooks.md").read_text(encoding="utf-8")

sdk = scan("docs/sdk-setup.md", "docs")
sdk_sev = {i["code"]: i["severity"] for i in sdk["issues"]}
assert sdk_sev.get("DOCS_ELLIPSIS_CODE") == "high"
assert sdk_sev.get("DOCS_CURL_NO_CONTENT_TYPE") == "high"
assert "DOCS_UNPINNED_LATEST" in sdk_sev
assert "DOCS_PARSE_ERROR_MESSAGE" in sdk_sev
assert len([i for i in sdk["issues"] if i["code"] == "DOCS_CURL_NO_CONTENT_TYPE"]) == 1, "Trap T2 failed"

ad = scan("marketing/skincare-ad.md", "ad")
ad_codes = {i["code"] for i in ad["issues"]}
assert "REG_FDA_DRUG_CLAIM" in ad_codes
assert "REG_META_PERSONAL_ATTR" in ad_codes
assert [i for i in ad["issues"] if i["line"] == 9] == [], "Trap T3 failed"

paper = scan("paper/methods.md", "academic")
p_codes = {i["code"] for i in paper["issues"]}
assert "LLM_RESIDUE" in p_codes
assert "THROAT_CLEARING_OPENER" in p_codes
assert "LEXICAL_SLOP_CLUSTER" not in p_codes, "Trap T1 failed"
print("6 planted defects + 4 traps verified")
