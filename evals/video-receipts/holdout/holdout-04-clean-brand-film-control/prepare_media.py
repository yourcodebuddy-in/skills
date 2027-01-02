#!/usr/bin/env python3
import os, subprocess, sys
REPO = sys.argv[1]
def ff(args):
    p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-y", "-v", "error", *args], capture_output=True, text=True, check=False)
    assert p.returncode == 0, f"ffmpeg failed: {p.stderr}"

mp4 = os.path.join(REPO, "brand_reel.mp4")
ff(["-f", "lavfi", "-i", "testsrc2=size=180x320:rate=30:duration=2.5",
    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=2.5",
    "-vf", "zscale=min=709:rin=limited:m=709:r=limited,setsar=1,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,format=yuv420p",
    "-af", "volume=+7dB", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-movflags", "+faststart", mp4])
