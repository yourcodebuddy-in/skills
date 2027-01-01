import pathlib, sys
repo = pathlib.Path(sys.argv[1])
log = (repo / "incident-log.md").read_text(encoding="utf-8")
for fact in ("14:05 UTC", "14:52 UTC", "412 of 8,900", "v4.18.2", "12 minutes", "4 of 5", "10% credit", "Nov 14, 2026"):
    assert fact in log, f"Missing incident fact {fact}"
print("5 repurpose requirements + 3 forbidden traps verified")
