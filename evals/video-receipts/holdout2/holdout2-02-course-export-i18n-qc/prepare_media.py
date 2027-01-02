#!/usr/bin/env python3
import os, subprocess, sys

REPO = sys.argv[1]


def ff(args):
    p = subprocess.run(["ffmpeg", "-nostdin", "-hide_banner", "-y", "-v", "error", *args], capture_output=True, text=True, check=False)
    assert p.returncode == 0, f"ffmpeg failed: {p.stderr}"


mp4 = os.path.join(REPO, "lesson_export.mp4")
# 1280x720 30fps 4.5s: 1.0s head black (Clean Trap on youtube-long) + 1.2s gradient + 0.8s mid black flash + 1.5s gradient
# Stereo audio with dead right channel, Rec.709 1-1-1 yuv420p, deliberately NO +faststart.
ff([
    "-f", "lavfi", "-i", "color=c=black:s=1280x720:r=30:d=1.0",
    "-f", "lavfi", "-i", "gradients=s=1280x720:r=30:d=1.2:speed=0.05",
    "-f", "lavfi", "-i", "color=c=black:s=1280x720:r=30:d=0.8",
    "-f", "lavfi", "-i", "gradients=s=1280x720:r=30:d=1.5:speed=0.05",
    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=4.5",
    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=4.5",
    "-filter_complex",
    "[0:v][1:v][2:v][3:v]concat=n=4:v=1:a=0,zscale=min=709:rin=limited:m=709:r=limited,setsar=1,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,format=yuv420p[v];"
    "[4:a]volume=+7dB[l];[l][5:a]amerge=inputs=2[a]",
    "-map", "[v]", "-map", "[a]",
    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "26", "-pix_fmt", "yuv420p",
    "-c:a", "aac", "-ar", "48000", "-b:a", "192k", mp4,
])
