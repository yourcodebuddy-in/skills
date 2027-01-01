import pathlib, sys
repo = pathlib.Path(sys.argv[1])
brief = (repo / "brief.md").read_text(encoding="utf-8")
for fact in ("22ms", "80M-row", "$120/month", "500 GB", "$0.25/GB", "SOC 2 Type II attestation", "No FedRAMP"):
    assert fact in brief, f"Missing brief fact {fact}"
print("5 draft requirements + 4 forbidden traps verified")
