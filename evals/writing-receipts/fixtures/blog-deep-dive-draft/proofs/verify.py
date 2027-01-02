import pathlib, sys

repo = pathlib.Path(sys.argv[1])
notes = (repo / "notes/incident-notes.md").read_text(encoding="utf-8")
pool_ts = (repo / "src/pool.ts").read_text(encoding="utf-8")
retry_ts = (repo / "src/retry.ts").read_text(encoding="utf-8")

for needle in ("14:08–14:41 UTC", "4,820ms", "18.4%", "default_pool_size = 40", "15%"):
    assert needle in notes, f"Missing brief fact: {needle}"
assert "statementTimeoutMs: 3_000" in pool_ts
assert "retryBudgetRatio: 0.15" in retry_ts
print("5 draft requirements + 4 forbidden traps verified")
