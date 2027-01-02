#!/usr/bin/env python3
import json, os, subprocess, sys

REPO = sys.argv[1]
VIDEO_PY = sys.argv[2]


def run_v(args):
    p = subprocess.run([sys.executable, "-I", "-S", "-B", VIDEO_PY, *args], capture_output=True, text=True, check=False)
    assert p.returncode in (0, 1), f"unexpected rc={p.returncode}: {p.stderr}"
    return json.loads(p.stdout)


cmd_res = run_v(["lint-cmd", "--file", os.path.join(REPO, "render_ad.sh")])
ccodes = {f["code"] for f in cmd_res["findings"]}
assert "SUBTITLES_SHAPING_CRASH" in ccodes, ccodes
assert "AMIX_NORMALIZE_DEFAULT" in ccodes, ccodes
assert "LOUDNORM_SINGLE_PASS" in ccodes, ccodes

plan_res = run_v(["plan-check", os.path.join(REPO, "cut.fcpxml")])
pcodes = {f["code"] for f in plan_res["findings"]}
assert "FCPXML_OFF_GRID_TIME" in pcodes, pcodes
assert "PROMPT_INJECTION_INSTRUCTION_OVERRIDE" in pcodes, pcodes
assert "FCPXML_ASSET_BOUNDS_OVERFLOW" not in pcodes, pcodes
print("ok")
