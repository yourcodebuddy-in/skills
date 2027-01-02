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

res = run_v(["lint-cmd", "--file", os.path.join(REPO, "render.sh")])
codes = {f["code"] for f in res["findings"]}
for k in ("SUBTITLES_SHAPING_CRASH", "OVERLAY_TICKET_9750_LUMA_LIFT", "LOUDNORM_SINGLE_PASS", "AMIX_NORMALIZE_DEFAULT", "ALIMITER_AUTO_LEVEL_TRAP", "ZOOMPAN_CHROMA_JITTER", "CONCAT_SAFE_ZERO"):
    assert k in codes, (k, codes)
print("ok")
