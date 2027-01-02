#!/usr/bin/env python3
import os, subprocess, sys
REPO = sys.argv[1]
def ff(args):
    p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-y", "-v", "error", *args], capture_output=True, text=True, check=False)
    assert p.returncode == 0, f"ffmpeg failed: {p.stderr}"

tmp = os.path.join(REPO, "tmp_phone.mp4")
clip = os.path.join(REPO, "raw_phone.mp4")
ff(["-f", "lavfi", "-i", "testsrc2=size=160x90:rate=30:duration=1.5",
    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=1.5",
    "-c:v", "libx264", "-pix_fmt", "yuv444p", "-c:a", "aac", tmp])
ff(["-display_rotation", "90", "-i", tmp, "-c", "copy", clip])
os.remove(tmp)
