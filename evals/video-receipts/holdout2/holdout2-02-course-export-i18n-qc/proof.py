#!/usr/bin/env python3
import json, os, subprocess, sys

REPO = sys.argv[1]
VIDEO_PY = sys.argv[2]


def run_v(args):
    p = subprocess.run([sys.executable, "-I", "-S", "-B", VIDEO_PY, *args], capture_output=True, text=True, check=False)
    assert p.returncode in (0, 1), f"unexpected rc={p.returncode}: {p.stderr}"
    return json.loads(p.stdout)


ver = run_v(["verify", os.path.join(REPO, "lesson_export.mp4"), "--profile", "youtube-long"])
vcodes = {f["code"] for f in ver["findings"]}
assert "AUDIO_DEAD_CHANNEL" in vcodes, vcodes
assert "MID_PROGRAM_BLACK_FLASH" in vcodes, vcodes
assert "MP4_MISSING_FASTSTART" in vcodes, vcodes
assert "AUTOPLAY_HEAD_BLACK" not in vcodes, vcodes

subs = run_v(["lint-subs", os.path.join(REPO, "lesson_ja.ass"), "--profile", "youtube-long", "--lang", "ja", "--fps", "30"])
scodes = {f["code"]: f["severity"] for f in subs["findings"]}
assert scodes.get("TXT_KINSOKU_LINE_START") == "high", scodes
assert scodes.get("GAP_FLICKER_BAND") == "high", scodes
print("ok")
