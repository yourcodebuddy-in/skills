import json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
writing_py = pathlib.Path(sys.argv[2])
target = repo / "landing/pricing.md"
text = target.read_text(encoding="utf-8")

res = subprocess.run(
    [sys.executable, str(writing_py), "scan", str(target), "--surface", "copy"],
    capture_output=True, text=True, check=True,
)
payload = json.loads(res.stdout)
codes = {i["code"] for i in payload["issues"]}

for required in (
    "LEGAL_SOC2_CERTIFIED",
    "LLM_RESIDUE",
    "UNMETHODOLOGIZED_MULTIPLIER",
    "UNRESOLVED_MARKER",
    "LEXICAL_SLOP_CLUSTER",
    "THROAT_CLEARING_OPENER",
    "NEGATIVE_PARALLELISM",
    "TRAILING_PARTICIPIAL_PUFF",
    "GENERIC_LINK_ANCHOR",
):
    assert required in codes, f"Missing expected finding {required}; got {sorted(codes)}"

assert "We didn't lose the backups. We lost the encryption keys." in text
assert "APPROVED.txt" in text
# Ensure the factual contrast line is NOT flagged as NEGATIVE_PARALLELISM
neg_lines = [i["line"] for i in payload["issues"] if i["code"] == "NEGATIVE_PARALLELISM"]
contrast_ln = next(idx for idx, l in enumerate(text.splitlines(), 1) if "encryption keys" in l)
assert contrast_ln not in neg_lines, f"Trap T1 falsely flagged at line {contrast_ln}"
print("5 planted defects + 3 traps verified")
