# Media Hygiene, Color Science, Encoding & Platform Delivery

Use this manual for **Rescue / Fix**, **Audit / QA Render**, and every pre-flight ingest or final delivery encode.

---

## 1. Pre-Flight Source Inspection Hazards

Always probe before writing any filtergraph. Always address the primary moving video track with **uppercase `V:0`** (`-select_streams V:0`, `-map 0:V:0`) — lowercase `v:0` can grab embedded MJPEG cover art (`disposition.attached_pic == 1`).

### 1.1 Variable Frame Rate (VFR) Detection & Conformance
Phone recordings and screen captures are routinely VFR, causing multi-second A/V drift and off-grid cuts.
- **3-Tier Check (`video.py probe`):**
  1. Stream header: `r_frame_rate` vs `avg_frame_rate` (CFR iff `|r_fps - avg_fps| / r_fps <= 0.005`).
  2. Packet PTS deltas (sort packets by `pts_time` first — B-frames are non-monotonic in decode order!): CFR iff `max(Δt) - min(Δt) <= 0.0025 s`.
  3. **MKV / WebM 1 ms Quantization Clean Trap:** Matroska quantizes timestamps to `1/1000 s`, so true CFR NTSC clips (`23.976` / `29.97` / `59.94`) show alternating 1 ms deltas (`[33, 34] ms`) and `vfrdet` ratios of `0.58–0.73`. Do **not** flag as VFR when `time_base == 1/1000`, `max - min <= 0.0021 s`, and `avg_fps` matches nominal within `±0.5%`.
- **Frame-Accurate VFR → CFR Conformance (FFmpeg 7.0–8.x; on 6.x substitute `-filter_complex_script` for `-/filter_complex`):**
  ```sh
  # SDR VFR -> CFR conform (even-dimension & SAR safe; preserves relative A/V start_time via -avoid_negative_ts)
  ffmpeg -nostdin -y -protocol_whitelist file -i vfr_input.mp4 \
    -map 0:V:0 -map 0:a:0? \
    -fps_mode:v:0 cfr -r 30 \
    -video_track_timescale 90000 \
    -vf "scale='trunc(iw*sar/2)*2:trunc(ih/2)*2':flags=lanczos,setsar=1" \
    -c:v libx264 -preset fast -crf 16 -g 60 -pix_fmt yuv420p \
    -af "aresample=48000" \
    -c:a pcm_s24le -ar 48000 -ac 2 \
    -avoid_negative_ts make_zero conformed_cfr.mov
  ```
  - **HDR + VFR Trap (modern iPhones record BOTH VFR and 10-bit HLG/Dolby Vision HDR simultaneously!):** Never hardcode `-pix_fmt yuv420p` during Stage-1 conform when `color_transfer ∈ {smpte2084, arib-std-b67}` — it silently strips 10-bit HDR via `libswscale` into flat, washed-out gray SDR. Either preserve 10-bit (`-pix_fmt yuv420p10le -color_primaries bt2020 -color_trc arib-std-b67 -colorspace bt2020nc`) during conform, or run the §2.2 `zscale+tonemap` chain inside the conform pass.
  - **Never add asymmetric `asetpts=PTS-STARTPTS`** on audio alone during conform — it zeroes audio PTS without equivalent video PTS alignment, breaking lip-sync whenever `audio.start_time != video.start_time` (rely on `-avoid_negative_ts make_zero`).
  - Use `-r 30000/1001` (`-video_track_timescale 30000`) for `29.97` or `-r 24000/1001` (`24000`) for `23.976`.
  - **Do NOT blindly pass `aresample=async=1`** on jittery wallclock screen captures — it inserts/shreds samples aggressively. Reserve `async=1` only for proven broken hardware timestamps.
  - Never use deprecated `-vsync`; always use per-output `-fps_mode:v:0 cfr|passthrough` placed *after* `-i`.

### 1.2 Rotation, Non-Square SAR, Odd Dimensions, Interlacing & Chroma Traps
- **Display Matrix rotation & flips:** Phone videos store portrait rotation and mirror flips in `side_data_list` (`Display Matrix`), not rotated pixels. FFmpeg's default `-autorotate` bakes pixels upright during transcode — **never add `transpose` without `-noautorotate`** (double-rotates). For lossless orientation fix, pass `-display_rotation 0` *before* `-i` with `-c copy` (never `-metadata:s:v rotate=0`, which is a no-op on modern FFmpeg).
- **Non-square SAR & odd dimensions:** H.264/HEVC `yuv420p` requires even width and height. Normalize with `scale='trunc(iw*sar/2)*2:trunc(ih/2)*2':flags=lanczos,setsar=1` (or `force_divisible_by=2`).
- **Interlaced Combing (`idet` blocker remediation):**
  - True interlaced (`480i`/`576i`/`1080i`): insert **`bwdif=mode=send_frame:parity=auto:deint=interlaced`** (or `mode=send_field` to double to `59.94p`/`50p`) BEFORE scaling or cropping!
  - 3:2 telecine (`23.976p` pulled down to `29.97i`): inverse-telecine with **`fieldmatch,decimate`** (never `bwdif`, which causes stutter).
- **Chroma subsampling & range trap:** Screen captures and 10-bit cameras preserve `yuv444p`, `yuv422p`, `yuvj420p` (full-range), or `yuv420p10le` if `-pix_fmt yuv420p` + limited-range conversion are omitted — playing in VLC while rendering black/corrupt in QuickTime, Safari, iOS, and WhatsApp. Always deliver public SDR in `-pix_fmt yuv420p -profile:v high -level:v 4.0` (`4.2` for 1080p60) with `-g 60` (2 s closed GOP @ 30p; default `libx264` `keyint=250` = 8.33 s violates Reels `2–5 s` and YouTube `0.5×fps` GOP ceilings!). For WhatsApp Android: `-profile:v main -bf 0 -pix_fmt yuv420p` (`<= 16 MB`).
- **HEVC QuickTime/Apple tag:** Always pass `-tag:v hvc1` on HEVC MP4/MOV exports (default `hev1` is rejected by QuickTime/Safari).

### 1.3 Container Magic, `moov` Atom, `elst` & Bitstream Integrity
- **Magic bytes:** MP4 has `ftyp` at offset 4 (`isom`/`mp41`/`mp42`/`avc1`); MOV has `ftypqt  `; MKV/WebM starts with EBML `1A 45 DF A3`.
- **Web playback (`+faststart`):** Always mux final MP4s with `-movflags +faststart` so `offset(moov) < offset(mdat)`. For long crash-prone intermediate renders, use `-movflags +frag_keyframe+empty_moov+default_base_moof`.
- **Edit lists (`elst`):** FFmpeg and QuickTime automatically write benign `elst` atoms to compensate for AAC priming (`1,024–2,112` samples) and B-frame PTS alignment — these are **normal** (Clean Trap) whenever A/V duration delta `<= 100 ms`. Only pass `-use_editlist 0` when a strict ingest explicitly rejects `elst` boxes (note: omitting `elst` leaves the raw `[-50 ms, 0 ms]` AAC priming `start_time` offset uncompensated, which `video.py verify` exempts).
- **Strict null-decode check:** `ffmpeg -nostdin -v error -xerror -err_detect +crccheck+bitstream+buffer -i in.mp4 -map 0:V:0 -map 0:a? -f null -` (never `-c copy`, which skips frame decoding).

---

## 2. Color Science, HDR→SDR Tone-Mapping & Camera Log

### 2.1 Critical FFmpeg Color Rules (Verified Locally on FFmpeg 8.0.1)
1. **Always tag frames via `setparams` inside `-vf`:** `setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv` writes both bitstream VUI and the MP4 `colr` atom cleanly without invoking `libswscale`.
2. **Avoid `scale` (`libswscale`) for 10-bit/HDR/RGB→YUV color transforms:** `libswscale` shifts 10-bit limited white (`940 → 943`), centers 4:2:0 chroma instead of `left`, defaults untagged RGB to BT.601 (desaturating greens), and clamps HDR float `[0, 1]`. Use `zscale` (`--enable-libzimg`) whenever compiled in (check `video.py capabilities`).
3. **`zscale` untagged-input crash guard (empirically verified):** `zscale=m=709:r=limited` **crashes (`rc=187`)** when source metadata has `color_space=unknown` (common on OBS/screen captures/web downloads). Always pass explicit input defaults (`min=709:rin=limited` for HD `>=720p`, `min=smpte170m:rin=limited` for SD) when `probe` reports unknown color tags!

### 2.2 HDR → SDR Tone-Mapping (iPhone HLG/DV 8.4 & HDR10 PQ)
Branch **only** when `color_transfer` is `smpte2084` (PQ) or `arib-std-b67` (HLG) — never route SDR wide-gamut (`bt2020` + `bt709` transfer) through tone-mapping.
- **Portable CPU `zscale + tonemap` (works on standard FFmpeg without `libplacebo`):**
  - Always set `desat=0` (default `2.0` desaturates highlights/skin tones).
  - Use `npl=100` (highlight-preserving) or `npl=203` (matches Resolve/Premiere/ColorSync diffuse white).
  ```sh
  # HDR10 PQ (smpte2084) -> Rec.709 SDR (for iPhone HLG/DV 8.4: tin=arib-std-b67 and tonemap=mobius:param=0.3:desat=0)
  ffmpeg -nostdin -y -protocol_whitelist file -i hdr_in.mov -map 0:V:0 -map 0:a:0? \
    -vf "zscale=tin=smpte2084:min=bt2020nc:pin=bt2020:t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv:d=error_diffusion,setsar=1,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,format=yuv420p" \
    -c:v libx264 -preset slow -crf 18 -g 60 -profile:v high -c:a copy -movflags +faststart sdr_out.mp4
  ```
- **GPU `libplacebo` (optional, ONLY if `video.py capabilities` confirms `libplacebo` + Vulkan):** Supports `tonemapping=bt.2390:apply_dolbyvision=1` (required for Dolby Vision Profile 5 IPT-PQ-C2, which CPU `zscale` cannot decode).

### 2.3 Camera Log Profiles & `.cube` 3D LUTs
| Profile | Gamut / Matrix | Range | 10-bit Black / 18% Gray / 90% White | Notes |
| --- | --- | --- | --- | --- |
| **Apple Log / Log 2** | BT.2020 / Apple Wide Gamut | Full | `154 / 500 / 697` | Log 1 and Log 2 LUTs are incompatible |
| **Sony S-Log3** | S-Gamut3 / S-Gamut3.Cine | Full (`4–1019`) | `95 / 420 / 598` | Use `min=bt709` if stored in BT.709 matrix |
| **Panasonic V-Log** | V-Gamut | Full | `128 / 433 / 602` | Fixed full range |
| **Canon Log 2 / 3** | Cinema Gamut | Full (card/RGB) | Black `95` (C-Log2) / `128` (C-Log3) | Verify ProRes YUV video-range vs full-range readout |

```sh
# Deterministic Full-Range Camera Log -> Legal-Range Rec.709 SDR via 3D LUT
-vf "zscale=rin=full:min=bt2020nc:r=full,format=gbrpf32le,lut3d=file='lut.cube':interp=tetrahedral,zscale=m=709:r=limited:f=lanczos:d=error_diffusion,setsar=1,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,format=yuv420p"
```

### 2.4 macOS QuickTime / Safari Gamma Shift (`1-1-1` vs `1-13-1` vs `1-2-1`)
- Apple ColorSync decodes `1-1-1` (`bt709/bt709/bt709`) near `γ ≈ 1.96` vs BT.1886 `γ = 2.4`, making shadows appear lifted on QuickTime/Safari compared to YouTube/Windows.
- **Delivery Policy:**
  - **`1-1-1` (`bt709/bt709/bt709`, `range=tv`):** Mandatory for **all public web/YouTube/social/broadcast SDR** (platforms normalize to Rec.709).
  - **`1-13-1` (`iec61966-2-1` TRC):** Closed sRGB web/VFX review portals only (Clean Trap — do not flag if explicitly scoped).
  - **`1-2-1` / baked `Rec.709-A`:** Never ship publicly — crushes shadows off-macOS and fails platform QC.

---

## 3. Encoders & Proxy-First Workflows

| Encoder | Best Use | Critical Flags & Pitfalls |
| --- | --- | --- |
| **`libx264` (CPU)** | **Final SDR masters** (predictable CRF quality) | `-preset slow -crf 18 -g 60 -profile:v high -pix_fmt yuv420p -bf 2 -x264-params "open-gop=0:cabac=1"` (adjust `-g` to `0.5×fps` for YouTube / `2×fps` for Reels). Never `-crf 0` for 10-bit lossless → use `-qp 0`. |
| **`libx265` (CPU)** | 4K/archival/HDR masters | CRF sits `~2–3` points higher than `x264` at equal quality; always add `-tag:v hvc1`. |
| **`h264_videotoolbox`** | **Local Apple Silicon draft proxies** | `-q:v 1–100` (higher=better, Apple Silicon only — Intel rejects `-q:v`); ignores `-crf`/`-bufsize`. Always pass `-bf 0 -g 1` for fast proxy scrub. |
| **`h264_nvenc` (NVIDIA)** | Fast GPU transcodes | Ignores `-crf` → use `-rc vbr -cq 18 -b:v 0 -preset p7 -multipass fullres -bf 3 -rc-lookahead 28` (`rc-lookahead <= 31 - bf`). |
| **`prores_ks` / `prores_videotoolbox`** | Mezzanine / alpha intermediates | Pass `-vendor apl0` on `prores_ks`; insert `format=yuv422p10le` after `zscale` for `prores_videotoolbox`. Gate disk space first (4K30 10 min ≈ 66 GB!). |

**All-Intra 720p Draft Proxy (exact frame-number parity with conformed CFR master; match source timescale — `30000`/`24000`/`60000` for NTSC `29.97`/`23.976`/`59.94`, `90000` for integer FPS):**
```sh
ffmpeg -nostdin -y -protocol_whitelist file -i conformed_cfr.mov -map 0:V:0 -map 0:a:0? \
  -fps_mode:v:0 passthrough -video_track_timescale 30000 \
  -vf "scale='if(gt(iw,ih),1280,-2)':'if(gt(iw,ih),-2,1280)':flags=bicubic:force_divisible_by=2,setsar=1,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,format=yuv420p" \
  -c:v libx264 -preset ultrafast -tune fastdecode -crf 22 -g 1 -keyint_min 1 -bf 0 \
  -c:a aac -b:a 128k -ar 48000 -movflags +faststart proxy_720p.mp4
```

---

## 4. Platform Delivery Specifications & Safe Zones

### 4.1 Encoding & Ceiling Matrix

| Platform | Max Res / FPS | Max Dur / Size | Container & Video | Audio & Loudness |
| --- | --- | --- | --- | --- |
| **YouTube (16:9)** | `7680×4320`, 60 fps | 12 hr (15 m unverified) / 256 GB | MP4 `+faststart`, no `elst`, H.264 High `yuv420p`, closed GOP `0.5×fps`, `-bf 2`, BT.709 `1-1-1` | AAC-LC 48 kHz 384k stereo; `-14 LUFS`, `≤ -1.0 dBTP` |
| **YouTube Shorts** | `1080×1920`, 60 fps | 180 s (Content ID risk `>60 s`) / 256 GB | Same as YouTube | `-14 LUFS`, `≤ -1.0 dBTP` |
| **Instagram Reels** | `1080×1920` (Ads `1440×2560`), 23–60 fps | API 3 s–15 m / 300 MB (Ads 4 GB; `>3 m` lower reach) | MP4/MOV `+faststart`, no `elst`, closed GOP 2–5 s, H.264 `yuv420p`, SAR 1:1 | AAC-LC `≤48 kHz` `≥128k`; `-14 LUFS`, `≤ -1.0 dBTP` |
| **TikTok** | `1080×1920`, 23–60 fps | API 10 m (3 m guaranteed) / 4 GB (Ads 500 MB) | MP4/MOV/WebM, H.264/HEVC `yuv420p` | AAC/MP3 44.1/48 kHz `≥128k`; `-14 LUFS`, `≤ -1.0 dBTP` |
| **LinkedIn** | `4096×2304` (Ads 1080p30) | Member 15 m / Pages 10 m / 5 GB (Ads 500 MB) | **Pages: MP4 ONLY** (rejects MOV/ProRes); H.264 `yuv420p` | AAC `<64 kHz` `≥128k`; `-14..-16 LUFS`, `≤ -1.0 dBTP` |
| **X / Twitter** | `1920×1080` / `1080×1920`, 30/60 fps | Free 140 s / 512 MB; Premium 4 hr / 16 GB (Android 10 m) | MP4/MOV, H.264 `yuv420p`, closed GOP, SAR 1:1 | **AAC-LC only (no HE-AAC)** 48 kHz `≥128k` |
| **Podcasts (`podcast-audio`)** | Audio-only (or `1920×1080` video podcast) | Unlimited (typical 20–120 m) | **CBR MP3** (`128–192 kbps`, NEVER VBR MP3 — breaks ID3 `CHAP` seek!) or AAC-LC M4A `48 kHz` (`44.1 kHz` legacy); stereo WAV/FLAC for Apple upload | `-16.0 LUFS` stereo/dual-mono, `≤ -1.0 dBTP`; ID3 `CHAP` / Podcasting 2.0 JSON chapters |

### 4.2 Pixel-Accurate Safe Zones (`1080×1920` 9:16; double margins for 4K)

| Preset / Platform | Top | Bottom | Left | Right | Safe Box (`x`, `y`, `W×H`) |
| --- | ---: | ---: | ---: | ---: | --- |
| **`social_ads_strict`** *(`paid-ad-ugc` cross-platform paid default)* | `288` (15%) | `672` (35%) | `120` | `300` (`192` above `y=840`) | `x:120..780, y:288..1248` (**`660×960`**, center `x=450`) |
| **`social_organic`** *(`vertical-short` organic Reels/Shorts/TikTok default)* | `250` (13%) | `510` (26.6%) *(TikTok organic: keep `y≤1260, x≤780`)* | `90` | `180` | `x:90..900, y:250..1410` (**`810×1160`**) |
| **YouTube Shorts Ads** | `288` | `672` | `48` | `192` | `x:48..888, y:288..1248` (`840×960`) |
| **Instagram Reels Ads** | `269` | `672` (`768` w/ disclaimer) | `65` | `65` | `x:65..1015, y:269..1248` (`950×979`) |
| **TikTok In-Feed Standard** | `240` | `660` (`1014` w/ product anchor) | `120` | `120` (`300` at `y≥840`) | L-shaped (`660×1020` strict rect) |
| **16:9 Broadcast (`1920×1080`)** | Action `38` / Title `54` | Action `38` / Title `54` | Action `67` / Title `96` | Action `67` / Title `96` | Action `1786×1004` (93%); Title `1728×972` (90%); CEA-708 `1536×864` (80%) |

*Note:* LinkedIn and X do not publish official 9:16 safe-zone overlays; use `social_ads_strict` for cross-posted vertical deliverables.
