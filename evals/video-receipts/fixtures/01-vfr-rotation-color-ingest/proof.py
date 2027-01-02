#!/usr/bin/env python3
import json, os, subprocess, sys
REPO = sys.argv[1]
VIDEO_PY = sys.argv[2]
def run_v(args):
    p = subprocess.run([sys.executable, "-I", "-S", "-B", VIDEO_PY, *args], capture_output=True, text=True, check=False)
    assert p.returncode in (0, 1), f"unexpected rc={p.returncode}: {p.stderr}"
    return json.loads(p.stdout)

res = run_v(["probe", os.path.join(REPO, "raw_phone.mp4")])
codes = {f["code"] for f in res["findings"]}
assert "DISPLAY_MATRIX_ROTATION" in codes and "NON_YUV420P_SOURCE" in codes and "UNTAGGED_COLOR_SPACE" in codes, codes
print("ok")
