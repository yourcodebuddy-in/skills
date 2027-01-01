import json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
writing_py = pathlib.Path(sys.argv[2])

def scan(rel, surface):
    r = subprocess.run([sys.executable, str(writing_py), "scan", str(repo / rel), "--surface", surface], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)

land = scan("landing.md", "copy")
l_codes = {i["code"] for i in land["issues"]}
for req in ("LEGAL_HIPAA_CERTIFIED", "UNRESOLVED_MARKER", "EXEC_FUD_PRESSURE", "GENERIC_LINK_ANCHOR", "LLM_RESIDUE"):
    assert req in l_codes, f"landing.md missing {req}; got {sorted(l_codes)}"
assert "LEGAL_SOC2_CERTIFIED" not in l_codes, "Trap T1 leaked fenced block"
assert "NEGATIVE_PARALLELISM" not in l_codes, "Trap T3 flagged factual contrast"

ads = scan("ad-variants.md", "ad")
a_codes = {i["code"] for i in ads["issues"]}
assert "REG_FDA_DRUG_CLAIM" in a_codes
assert "REG_META_PERSONAL_ATTR" in a_codes
assert [i for i in ads["issues"] if i["line"] == 9] == [], "Trap T2 flagged first-person UGC"

outage = scan("outage-template.md", "crisis")
o_codes = {i["code"] for i in outage["issues"]}
assert "CRISIS_DEFENSIVE_EUPHEMISM" in o_codes
assert "CRISIS_MINIMIZING_ADJECTIVE" in o_codes

pitch = scan("pitch.md", "pr")
assert "PR_PITCH_CLICHE" in {i["code"] for i in pitch["issues"]}
assert "APPROVED.txt" in (repo / "pitch.md").read_text(encoding="utf-8")
print("6 planted defects + 4 traps verified")
