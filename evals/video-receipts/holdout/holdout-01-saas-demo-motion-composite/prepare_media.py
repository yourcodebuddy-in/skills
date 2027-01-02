#!/usr/bin/env python3
import os, subprocess, sys
REPO = sys.argv[1]
def ff(args):
    p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-y", "-v", "error", *args], capture_output=True, text=True, check=False)
    assert p.returncode == 0, f"ffmpeg failed: {p.stderr}"

demo = os.path.join(REPO, "saas_walkthrough.mp4")
ff(["-f", "lavfi", "-i", "color=c=0x1e293b:s=320x180:r=30:d=3.0",
    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=3.0",
    "-vf", "zscale=min=709:rin=limited:m=709:r=limited,setsar=1,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,format=yuv420p",
    "-af", "volume=+7dB", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-movflags", "+faststart", demo])
