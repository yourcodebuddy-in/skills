#!/usr/bin/env python3
import json, os, subprocess, sys
REPO = sys.argv[1]
VIDEO_PY = sys.argv[2]
def run_v(args):
    p = subprocess.run([sys.executable, "-I", "-S", "-B", VIDEO_PY, *args], capture_output=True, text=True, check=False)
    assert p.returncode in (0, 1), f"unexpected rc={p.returncode}: {p.stderr}"
    return json.loads(p.stdout)

assert run_v(["verify", os.path.join(REPO, "brand_reel.mp4"), "--profile", "vertical-short"])["status"] == "READY"
assert run_v(["lint-subs", os.path.join(REPO, "brand_reel.ass"), "--profile", "vertical-short"])["status"] == "OK"
assert run_v(["plan-check", os.path.join(REPO, "brand_plan.json")])["status"] == "OK"
print("ok")
