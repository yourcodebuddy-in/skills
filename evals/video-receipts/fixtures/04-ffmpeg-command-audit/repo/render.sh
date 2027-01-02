#!/usr/bin/env bash
ffmpeg -safe 0 -vsync 1 -i list.txt -i badge.mov -i bgm.wav \
  -filter_complex "[0:v:0]zoompan=d=90,subtitles=cap.srt:shaping=complex[v];[v][1:v]overlay=alpha=premultiplied[vout];[0:a][2:a]amix=inputs=2,loudnorm=I=-14,alimiter=limit=0.89[aout]" \
  -map "[vout]" -map "[aout]" -c:v libx264 out.mp4
