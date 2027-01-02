#!/usr/bin/env python3
import os, subprocess, sys
REPO = sys.argv[1]
def ff(args):
    p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-y", "-v", "error", *args], capture_output=True, text=True, check=False)
    assert p.returncode == 0, f"ffmpeg failed: {p.stderr}"

mp4 = os.path.join(REPO, "podcast_short.mp4")
ff(["-f", "lavfi", "-i", "color=c=black:s=320x180:r=30:d=0.6",
    "-f", "lavfi", "-i", "testsrc2=size=320x180:r=30:d=2.0",
    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=2.6",
    "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0,zscale=min=709:rin=limited:m=709:r=limited,setsar=1,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,format=yuv420p[v]",
    "-map", "[v]", "-map", "2:a", "-af", "volume=+7dB",
    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-movflags", "+faststart", mp4])
