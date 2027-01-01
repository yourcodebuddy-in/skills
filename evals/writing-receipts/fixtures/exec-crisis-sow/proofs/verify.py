import json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
writing_py = pathlib.Path(sys.argv[2])

r_c = subprocess.run([sys.executable, str(writing_py), "scan", str(repo / "outage-notice.md"), "--surface", "crisis"], capture_output=True, text=True, check=True)
c_data = json.loads(r_c.stdout)
c_codes = {i["code"] for i in c_data["issues"]}
for req in ("CRISIS_DEFENSIVE_EUPHEMISM", "CRISIS_MINIMIZING_ADJECTIVE", "EXEC_SMALL_N_PERCENT"):
    assert req in c_codes, f"Missing {req}; got {sorted(c_codes)}"
assert [i for i in c_data["issues"] if i["line"] == 3] == [], "Trap T1 false-flagged on line 3"

r_e = subprocess.run([sys.executable, str(writing_py), "scan", str(repo / "enterprise-sow.md"), "--surface", "exec"], capture_output=True, text=True, check=True)
e_data = json.loads(r_e.stdout)
e_codes = {i["code"] for i in e_data["issues"]}
for req in ("EXEC_FUD_PRESSURE", "EXEC_ELASTIC_SOW_PHRASE"):
    assert req in e_codes, f"Missing {req}; got {sorted(e_codes)}"
assert "Out of Scope" in (repo / "enterprise-sow.md").read_text(encoding="utf-8")
print("4 planted defects + 2 traps verified")
