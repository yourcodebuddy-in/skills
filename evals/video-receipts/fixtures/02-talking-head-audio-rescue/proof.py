#!/usr/bin/env python3
import json, os, subprocess, sys
REPO = sys.argv[1]
VIDEO_PY = sys.argv[2]
def run_v(args):
    p = subprocess.run([sys.executable, "-I", "-S", "-B", VIDEO_PY, *args], capture_output=True, text=True, check=False)
    assert p.returncode in (0, 1), f"unexpected rc={p.returncode}: {p.stderr}"
    return json.loads(p.stdout)

res = run_v(["probe", os.path.join(REPO, "interview_a.mp4"), os.path.join(REPO, "interview_b.mp4")])
codes = {f["code"] for f in res["findings"]}
assert res["media_stop"] is True and "AUDIO_DEAD_CHANNEL" in codes and "AUDIO_PHASE_INVERTED" in codes, codes
print("ok")
