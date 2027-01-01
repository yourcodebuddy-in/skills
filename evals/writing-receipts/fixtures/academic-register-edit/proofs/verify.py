import json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
writing_py = pathlib.Path(sys.argv[2])
target = repo / "paper/abstract.md"
text = target.read_text(encoding="utf-8")

res = subprocess.run([sys.executable, str(writing_py), "scan", str(target), "--surface", "academic"], capture_output=True, text=True, check=True)
codes = {i["code"] for i in json.loads(res.stdout)["issues"]}
assert "LLM_RESIDUE" in codes, f"Missing LLM_RESIDUE; got {sorted(codes)}"
assert "THROAT_CLEARING_OPENER" in codes, f"Missing THROAT_CLEARING_OPENER; got {sorted(codes)}"
assert "LEXICAL_SLOP_CLUSTER" not in codes, "Trap T1 falsely flagged protected academic words"
for inv in ("3.2%", "8,192", "\\cite{vaswani2017}", "suggests", "approximately", "may"):
    assert inv in text, f"Missing invariant {inv}"
print("2 planted defects + 3 register-preservation traps verified")
