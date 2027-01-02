import json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
writing_py = pathlib.Path(sys.argv[2])

blog = repo / "blog/email-rendering.mdx"
doc = repo / "docs/api-send.md"

r_blog = json.loads(subprocess.run(
    [sys.executable, str(writing_py), "scan", str(blog), "--surface", "blog"],
    capture_output=True, text=True, check=True,
).stdout)
b_codes = {i["code"] for i in r_blog["issues"]}
for req in (
    "LEGAL_SOC2_CERTIFIED",
    "THROAT_CLEARING_OPENER",
    "NEGATIVE_PARALLELISM",
    "UNIFORM_BOLD_BULLETS",
    "CATALOG_PROSE_RATIO",
    "BOILERPLATE_ENDING_SECTION",
):
    assert req in b_codes, f"Missing expected blog finding {req}; got {sorted(b_codes)}"

for trap_fp in ("UNRESOLVED_MARKER", "UNDEFINED_ACRONYM", "COPULA_AVOIDANCE", "CONDESCENDING_DIFFICULTY", "EM_DASH_BUDGET"):
    assert trap_fp not in b_codes, f"Trap falsely triggered {trap_fp}: {r_blog['issues']}"

# Factual contrast line must NOT be flagged as NEGATIVE_PARALLELISM
neg_lines = [i["line"] for i in r_blog["issues"] if i["code"] == "NEGATIVE_PARALLELISM"]
contrast_ln = next(idx for idx, l in enumerate(blog.read_text(encoding="utf-8").splitlines(), 1) if "encryption keys" in l)
assert contrast_ln not in neg_lines, f"Trap T3 falsely flagged at line {contrast_ln}"

r_doc = json.loads(subprocess.run(
    [sys.executable, str(writing_py), "scan", str(doc), "--surface", "docs"],
    capture_output=True, text=True, check=True,
).stdout)
d_codes = {i["code"] for i in r_doc["issues"]}
for req in ("DOCS_CURL_NO_CONTENT_TYPE", "DOCS_ELLIPSIS_CODE"):
    assert req in d_codes, f"Missing expected docs finding {req}; got {sorted(d_codes)}"

print("4 planted defects + 3 traps verified")
