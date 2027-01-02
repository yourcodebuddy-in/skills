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

res = run_v(["lint-subs", os.path.join(REPO, "reel_ar.ass"), "--profile", "paid-ad-ugc", "--lang", "ar", "--fps", "30"])
codes = {f["code"] for f in res["findings"]}
for k in ("WCAG_SUBTITLE_CONTRAST_FAIL", "SAFE_ZONE_BOTTOM_COLLISION", "TXT_CPS_EXCEEDED", "GAP_FLICKER_BAND", "ASS_COMPLEX_ENCODING_NOT_AUTO", "ASS_TAG_MID_SHAPED_WORD"):
    assert k in codes, (k, codes)
print("ok")
