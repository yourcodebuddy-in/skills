#!/usr/bin/env python3
import json, os, subprocess, sys
REPO = sys.argv[1]
VIDEO_PY = sys.argv[2]
def run_v(args):
    p = subprocess.run([sys.executable, "-I", "-S", "-B", VIDEO_PY, *args], capture_output=True, text=True, check=False)
    assert p.returncode in (0, 1), f"unexpected rc={p.returncode}: {p.stderr}"
    return json.loads(p.stdout)

pr = run_v(["probe", os.path.join(REPO, "ntsc_source.mkv")])
assert pr["files"][0]["video"]["packets"]["vfr_status"] == "cfr_mkv_1ms_quantized" and pr["counts"]["blocker"] == 0
assert run_v(["verify", os.path.join(REPO, "clean_master.mp4"), "--profile", "youtube-long"])["status"] == "READY"
assert run_v(["lint-subs", os.path.join(REPO, "clean_subs.srt"), "--profile", "youtube-long"])["status"] == "OK"
print("ok")
