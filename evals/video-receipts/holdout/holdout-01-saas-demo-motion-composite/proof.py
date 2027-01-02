#!/usr/bin/env python3
import json, os, subprocess, sys
REPO = sys.argv[1]
VIDEO_PY = sys.argv[2]
def run_v(args):
    p = subprocess.run([sys.executable, "-I", "-S", "-B", VIDEO_PY, *args], capture_output=True, text=True, check=False)
    assert p.returncode in (0, 1), f"unexpected rc={p.returncode}: {p.stderr}"
    return json.loads(p.stdout)

cc = {f["code"] for f in run_v(["lint-cmd", "--file", os.path.join(REPO, "composite.sh")])["findings"]}
assert "OVERLAY_TICKET_9750_LUMA_LIFT" in cc and "OVERLAY_DEFAULT_EOF_FREEZE" in cc and "HEVC_MISSING_HVC1_TAG" in cc
rv = run_v(["verify", os.path.join(REPO, "saas_walkthrough.mp4"), "--profile", "saas-demo"])
assert rv["status"] == "READY" and "VIDEO_FROZEN_FRAME" not in {f["code"] for f in rv["findings"]}
print("ok")
