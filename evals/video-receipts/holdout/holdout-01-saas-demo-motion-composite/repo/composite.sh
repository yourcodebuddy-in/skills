ffmpeg -protocol_whitelist file -i screen.mp4 -i hud.mov -filter_complex "[0:V:0][1:V:0]overlay=alpha=premultiplied" -c:v libx265 -pix_fmt yuv420p out.mp4
