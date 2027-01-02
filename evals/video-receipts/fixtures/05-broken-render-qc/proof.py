#!/usr/bin/env python3
import json, os, subprocess, sys
REPO = sys.argv[1]
VIDEO_PY = sys.argv[2]
def run_v(args):
    p = subprocess.run([sys.executable, "-I", "-S", "-B", VIDEO_PY, *args], capture_output=True, text=True, check=False)
    assert p.returncode in (0, 1), f"unexpected rc={p.returncode}: {p.stderr}"
    return json.loads(p.stdout)

res = run_v(["verify", os.path.join(REPO, "final_cut.mp4"), "--profile", "youtube-long"])
codes = {f["code"] for f in res["findings"]}
assert res["status"] == "BLOCKED"
for k in ("DELIVERY_NON_YUV420P", "MID_PROGRAM_BLACK_FLASH", "AUDIO_LOUDNESS_OUT_OF_RANGE"):
    assert k in codes, (k, codes)
print("ok")
