#!/usr/bin/env python3
import os, subprocess, sys
REPO = sys.argv[1]
def ff(args):
    p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-y", "-v", "error", *args], capture_output=True, text=True, check=False)
    assert p.returncode == 0, f"ffmpeg failed: {p.stderr}"

a = os.path.join(REPO, "interview_a.mp4")
b = os.path.join(REPO, "interview_b.mp4")
ff(["-f", "lavfi", "-i", "testsrc2=size=160x90:rate=30:duration=2",
    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=2",
    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=2",
    "-filter_complex", "[1:a][2:a]amerge=inputs=2[a]", "-map", "0:v", "-map", "[a]",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", a])
ff(["-f", "lavfi", "-i", "testsrc2=size=160x90:rate=30:duration=2.5",
    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=2.5",
    "-af", "pan=stereo|c0=c0|c1=-1*c0",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "pcm_s16le", b])
