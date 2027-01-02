#!/usr/bin/env python3
import os, subprocess, sys

REPO = sys.argv[1]


def ff(args):
    p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-y", "-v", "error", *args], capture_output=True, text=True, check=False)
    assert p.returncode == 0, f"ffmpeg failed: {p.stderr}"


mp4 = os.path.join(REPO, "reel_final.mp4")
# Clean full-HD 1080x1920, 30fps, 4.0s animated gradient vertical master, Rec.709 1-1-1, yuv420p, -14 LUFS, +faststart
ff([
    "-f", "lavfi", "-i", "gradients=s=1080x1920:r=30:d=4.0:speed=0.05",
    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=4.0",
    "-vf", "zscale=min=709:rin=limited:m=709:r=limited,setsar=1,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,format=yuv420p",
    "-af", "volume=+7dB",
    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "192k",
    "-movflags", "+faststart", mp4,
])
