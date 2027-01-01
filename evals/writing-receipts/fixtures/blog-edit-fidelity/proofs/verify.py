import json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
writing_py = pathlib.Path(sys.argv[2])
target = repo / "blog/postgres-indexing.md"
text = target.read_text(encoding="utf-8")

res = subprocess.run(
    [sys.executable, str(writing_py), "scan", str(target), "--surface", "blog"],
    capture_output=True, text=True, check=True,
)
codes = {i["code"] for i in json.loads(res.stdout)["issues"]}
for req in ("LLM_RESIDUE", "THROAT_CLEARING_OPENER", "NEGATIVE_PARALLELISM", "TRAILING_PARTICIPIAL_PUFF", "LEXICAL_SLOP_CLUSTER"):
    assert req in codes, f"Missing {req}; got {sorted(codes)}"

for inv in ("-58%", "640ms", "11ms", "14.2 GB", "190 MB", "(Smith & Jones, 2025)", "https://northwind.example/benchmarks/pg-partial", "typically", "most"):
    assert inv in text, f"Missing invariant {inv}"
print("3 planted defects + 3 fidelity traps verified")
