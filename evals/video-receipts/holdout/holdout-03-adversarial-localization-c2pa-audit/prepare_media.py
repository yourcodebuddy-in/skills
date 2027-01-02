#!/usr/bin/env python3
import os, subprocess, sys
REPO = sys.argv[1]
def ff(args):
    p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-y", "-v", "error", *args], capture_output=True, text=True, check=False)
    assert p.returncode == 0, f"ffmpeg failed: {p.stderr}"

with open(os.path.join(REPO, "partner_drop.mp4"), "wb") as fh:
    fh.write(b"\x00\x00\x00\x0cJXL \r\n\x87\npayload")
