#!/usr/bin/env python3
import json, os, subprocess, sys

REPO = sys.argv[1]
VIDEO_PY = sys.argv[2]

def run_v(args):
    p = subprocess.run([sys.executable, "-I", "-S", "-B", VIDEO_PY, *args], capture_output=True, text=True, check=False)
    assert p.returncode in (0, 1), f"unexpected rc={p.returncode}: {p.stderr}"
    return json.loads(p.stdout)

def ff(args):
    p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-y", "-v", "error", *args], capture_output=True, text=True, check=False)
    assert p.returncode == 0, f"ffmpeg failed: {p.stderr}"

r1 = run_v(["plan-check", os.path.join(REPO, "edit_plan.json")])
r2 = run_v(["plan-check", os.path.join(REPO, "handoff.fcpxml")])
r3 = run_v(["plan-check", os.path.join(REPO, "premiere.xml")])
c1 = {f["code"] for f in r1["findings"]}
c2 = {f["code"] for f in r2["findings"]}
c3 = {f["code"] for f in r3["findings"]}
assert "PLAN_ILLEGAL_DROP_FRAME" in c1 and "PLAN_TRANSITION_TAIL_HANDLE_OVERFLOW" in c1
assert "FCPXML_OFF_GRID_TIME" in c2 and "FCPXML_ASSET_BOUNDS_OVERFLOW" not in c2
assert "XMEML_DB_PASSED_AS_LINEAR_GAIN" in c3 and "XMEML_DOUBLE_ENCODED_AMP" in c3
print("ok")
