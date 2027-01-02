#!/usr/bin/env python3
import json, os, subprocess, sys
REPO = sys.argv[1]
VIDEO_PY = sys.argv[2]
def run_v(args):
    p = subprocess.run([sys.executable, "-I", "-S", "-B", VIDEO_PY, *args], capture_output=True, text=True, check=False)
    assert p.returncode in (0, 1), f"unexpected rc={p.returncode}: {p.stderr}"
    return json.loads(p.stdout)

cv = {f["code"] for f in run_v(["verify", os.path.join(REPO, "podcast_short.mp4"), "--profile", "vertical-short"])["findings"]}
assert "PROFILE_WRONG_ORIENTATION" in cv and "AUTOPLAY_HEAD_BLACK" in cv
assert "PLAN_SRC_OVERFLOW" in {f["code"] for f in run_v(["plan-check", os.path.join(REPO, "podcast_plan.json")])["findings"]}
print("ok")
