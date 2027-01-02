#!/usr/bin/env python3
import json, os, subprocess, sys
REPO = sys.argv[1]
VIDEO_PY = sys.argv[2]
def run_v(args):
    p = subprocess.run([sys.executable, "-I", "-S", "-B", VIDEO_PY, *args], capture_output=True, text=True, check=False)
    assert p.returncode in (0, 1), f"unexpected rc={p.returncode}: {p.stderr}"
    return json.loads(p.stdout)

rp = run_v(["probe", os.path.join(REPO, "partner_drop.mp4")])
assert rp["media_stop"] is True and "BLOCKED_JXL_MAGIC" in {f["code"] for f in rp["findings"]}
assert "XML_UNSAFE_DTD_OR_ENTITY" in {f["code"] for f in run_v(["plan-check", os.path.join(REPO, "partner_timeline.fcpxml")])["findings"]}
cs = {f["code"] for f in run_v(["lint-subs", os.path.join(REPO, "localized_zh.ass"), "--profile", "youtube-long", "--lang", "zh"])["findings"]}
assert "TXT_KINSOKU_LINE_START" in cs and "SECRET_LEAK_GITHUB_TOKEN" in cs
print("ok")
