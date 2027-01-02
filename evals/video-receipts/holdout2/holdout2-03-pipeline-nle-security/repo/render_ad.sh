#!/usr/bin/env bash
set -euo pipefail
ffmpeg -nostdin -protocol_whitelist file -i raw.mp4 -protocol_whitelist file -i bgm.wav \
  -filter_complex "[0:V:0]zscale=min=709:rin=limited:m=709:r=limited,setsar=1,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,subtitles=ad.srt:shaping=complex[v];[0:a:0][1:a:0]amix=inputs=2,loudnorm=I=-14:TP=-1.5:LRA=11[a]" \
  -map "[v]" -map "[a]" -c:v libx264 -pix_fmt yuv420p -c:a aac -ar 48000 -movflags +faststart out.mp4
