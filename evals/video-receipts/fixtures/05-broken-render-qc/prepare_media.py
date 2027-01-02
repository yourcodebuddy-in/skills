#!/usr/bin/env python3
import os, subprocess, sys
REPO = sys.argv[1]
def ff(args):
    p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-y", "-v", "error", *args], capture_output=True, text=True, check=False)
    assert p.returncode == 0, f"ffmpeg failed: {p.stderr}"

bad = os.path.join(REPO, "final_cut.mp4")
ff(["-f", "lavfi", "-i", "testsrc2=size=160x90:r=30:d=1.0",
    "-f", "lavfi", "-i", "color=c=black:s=160x90:r=30:d=0.6",
    "-f", "lavfi", "-i", "testsrc2=size=160x90:r=30:d=1.0",
    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=2.6",
    "-filter_complex", "[0:v][1:v][2:v]concat=n=3:v=1:a=0[v]",
    "-map", "[v]", "-map", "3:a", "-af", "volume=-12dB",
    "-c:v", "libx264", "-pix_fmt", "yuv444p", "-c:a", "aac", bad])
