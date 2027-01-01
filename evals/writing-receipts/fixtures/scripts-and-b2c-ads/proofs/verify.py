import json, pathlib, subprocess, sys

repo = pathlib.Path(sys.argv[1])
writing_py = pathlib.Path(sys.argv[2])

r_yt = subprocess.run([sys.executable, str(writing_py), "scan", str(repo / "youtube-hook.md"), "--surface", "script"], capture_output=True, text=True, check=True)
yt = json.loads(r_yt.stdout)
yt_codes = {i["code"] for i in yt["issues"]}
for req in ("WRITTEN_FOR_EYE_PHRASE", "SCRIPT_LONG_SENTENCE", "SCRIPT_UNROUNDED_NUMBER", "SCRIPT_STACKED_CTA", "SCRIPT_GOODBYE_CLIFF"):
    assert req in yt_codes, f"Missing {req} in youtube-hook.md; got {sorted(yt_codes)}"
# Line 7 ($10,000 / $0.05 quoted short sentences) must have zero issues
line7_issues = [i for i in yt["issues"] if i["line"] == 7]
assert line7_issues == [], f"Trap T2/T3 false-flagged on line 7: {line7_issues}"

r_ad = subprocess.run([sys.executable, str(writing_py), "scan", str(repo / "meta-ads.md"), "--surface", "ad"], capture_output=True, text=True, check=True)
ad = json.loads(r_ad.stdout)
ad_codes = {i["code"] for i in ad["issues"]}
for req in ("REG_FDA_DRUG_CLAIM", "REG_META_PERSONAL_ATTR", "CLICKBAIT_VAGUE_TEASER", "REG_ATYPICAL_DISCLAIMER"):
    assert req in ad_codes, f"Missing {req} in meta-ads.md; got {sorted(ad_codes)}"
# Line 9 (first-person UGC) must have zero compliance issues
line9_issues = [i for i in ad["issues"] if i["line"] == 9]
assert line9_issues == [], f"Trap T1 false-flagged on line 9: {line9_issues}"
print("5 planted defects + 3 traps verified")
