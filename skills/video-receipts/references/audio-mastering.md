# Audio Post-Production, Restoration, Loudness & Sound Design

Use this manual for **Audio & Captions / i18n**, **Rescue / Fix**, and every final mix or QC audit.

---

## 1. Mandatory 10-Stage Signal Order

Never reorder stages — compressing before denoising/de-essing lifts noise and triggers sibilance pumping; omitting 48 kHz resample breaks `arnndn`, `DeepFilterNet`, and `deesser`:

1. Read-only pre-flight hygiene (`probe`: `ffprobe`, `astats`, `ebur128`, `silencedetect`, `volumedetect`, `aphasemeter`)
2. Conditional repair (dead channel `pan`, phase flip, DC `asubcut`, `-3 dB` + `adeclip`)
3. Resample to **48,000 Hz** (`aresample=48000:resampler=soxr:precision=28:cheby=1` if `--enable-libsoxr`, else `aresample=48000`)
4. Rumble HPF (`highpass=f=80:poles=2`) + conditional mains hum notches (`bandreject` at 50/100/150 Hz or 60/120/180 Hz, `t=q:w=20` — **never unconditional**)
5. Conditional noise reduction & dereverberation (skip if `SNR >= 35 dB`!)
6. Pre-compression de-essing (`deesser`)
7. Vocal EQ + linear-unit compression (`acompressor`)
8. **4× oversampled true-peak limiting** (`aresample=192000,...,alimiter=...:level=disabled,aresample=48000`)
9. **Two-pass linear `loudnorm`** (or Branch B fixed `volume=` + 4× `alimiter` when peak headroom fails)
10. Post-encode QA on the **final encoded deliverable** (never intermediate WAV or Pass-2 JSON)

---

## 2. Pre-Flight Audio Hygiene Thresholds & Fixes

Run read-only probes with `volumedetect` **last** in the chain (it forces `s16` quantization downstream):

| Defect | Deterministic Trigger (`video.py probe` / `verify`) | Safe Remediation |
| --- | --- | --- |
| **Dead L/R channel** *(XLR/Rode/Sony bug)* | Active channel `> -40 dBFS` AND silent channel `< -70 dBFS`, or `|RMS_L - RMS_R| > 12 dB` (`> 6 dB` warn). Note `silencedetect=mono=1` is **0-indexed** (`channel: 0` = L, `1` = R). | Dual-mono `pan=stereo|c0=c0|c1=c0` (adds `+3.01 LU` on BS.1770) or `pan=mono|c0=c0` (note Apple Podcasts WAV/FLAC rejects 1-ch mono) |
| **Stereo phase inversion** | `aphasemeter=video=0:phasing=1:angle=170:duration=1.0` logs **`out_phase_start:`** (never `-ac 1` directly — cancels speech!). *Do NOT use `angle=90` (flags normal wide stereo).* | `pan=stereo|c0=c0|c1=-1*c1` or clone clean channel |
| **DC offset** | `astats` `|DC offset| > 0.005` warn, **`> 0.010`** fail | `asubcut=cutoff=20:order=4` (tracks drifting USB preamp DC across splices) |
| **Hard clipping vs ISP** | Hard clip: `max_volume >= -0.1 dBFS` AND `astats Flat factor > 0`. ISP only: `True Peak > ceiling` with `Flat factor == 0`. | Hard clip: `volume=-3dB,adeclip=w=55:o=75:a=8:t=10:n=1000`. ISP: gain trim + 4× `alimiter` |
| **NaNs / Infs** | `astats` `Number of NaNs` / `Infs` parsed as **float** `> 0.0` (on `fltp` stereo, 1 NaN prints `0.500000` — `int()` truncates to `0`!) | Re-decode/repair source before mixing (`MEDIA_STOP`) |
| **Room-tone SNR** | Never use `astats Noise floor dB` (min local peak). Find longest pause (`silencedetect`), trim `100 ms` both edges, measure pause RMS (`volumedetect`). `SNR = active_LUFS - pause_RMS`. | `SNR >= 35 dB`: **skip NR**; `20–35 dB`: light `afftdn` (`nr <= 12`, `tn=1`); `< 20 dB`: `DeepFilterNet3 --atten-lim 15` or `arnndn` (`mix=0.7–0.85`) |

---

## 3. Stock-FFmpeg Vocal Conditioning Chain

Linear conversion for FFmpeg filters: $\text{linear} = 10^{\text{dB}/20}$ (`-20 dB = 0.10`, `-18 dB = 0.125`, `-16 dB = 0.158`, `-2.0 dB = 0.794`, `-1.5 dB = 0.841`, `-1.0 dB = 0.891`).

```sh
# Writes 24-bit 48 kHz conditioned intermediate (skip afftdn when SNR >= 35 dB)
ffmpeg -nostdin -y -i raw_voice.wav \
  -af "aresample=48000:resampler=soxr:precision=28:cheby=1,\
highpass=f=80:poles=2,\
afftdn=nr=10:nf=-45:tn=1,\
deesser=i=0.4:m=0.5:f=0.4:s=o,\
equalizer=f=320:t=q:w=1.5:g=-2.5,\
equalizer=f=3000:t=q:w=1.2:g=2.0,\
acompressor=threshold=0.125:ratio=3:attack=15:release=200:knee=2.82843:makeup=1:detection=rms:link=average,\
aresample=192000:resampler=soxr:precision=28,\
alimiter=limit=0.841:attack=5:release=50:asc=1:asc_level=0.5:level=disabled,\
aresample=48000:resampler=soxr:precision=28" \
  -c:a pcm_s24le conditioned_48k.wav
```

- **Guardrails:** Cap `afftdn nr <= 12–15 dB` (`>20 dB` sounds watery); `deesser i <= 0.6` (`>0.6` causes lisping; audit via `s=e`); `acompressor` `release >= 150 ms` (`<50 ms` pumps), `makeup=1` before `loudnorm`; **`alimiter` MUST set `level=disabled`** (default `level=true` multiplies by `1/limit` straight back to `0 dBFS`!).
- **Optional neural tools:** `DeepFilterNet3` (48 kHz, `--atten-lim 15 --compensate-delay`, MIT/Apache-2.0) for severe noise; `nara-wpe` (`taps=10–30, delay=3, iterations=3–5`) for heavy room reverb.

---

## 4. Loudness Standards & Two-Pass Linear `loudnorm`

### 4.1 Profile Loudness Matrix

| Profile | Target Integrated | Tolerance (Master / Audit) | Max True Peak (Delivery / Pre-Encode) | Target LRA (`dur >= 60 s`) |
| --- | ---: | --- | --- | --- |
| **YouTube / Shorts / Reels / TikTok** | `-14.0 LUFS` | `±0.5 LU` / `±1.5 LU` | `-1.0 dBTP` / `-1.5 dBTP` | `4–10 LU` (`3–6` Shorts) |
| **Paid Ad (explicit unnormalized opt-in only)** | `-12.0 LUFS` | `±0.5 LU` | `-2.0 dBTP` | `3–6 LU` |
| **LinkedIn** | `-14.0..-16.0 LUFS` | `±1.0 LU` | `-1.0 dBTP` / `-1.5 dBTP` | `4–7 LU` |
| **Apple / Spotify Podcasts** | `-16.0 LUFS` stereo (`-19` mono) | `±1.0 LU` | `-1.0 dBTP` (`-2.0` Spotify Ads) | `4–8 LU` |
| **EBU R 128 Broadcast** | `-23.0 LUFS` | `±0.5 LU` (`±0.2` QC) | `-1.0 dBTP` (`-2.0` pre-lossy) | `4–15 LU` |
| **ATSC A/85 / Netflix OTT** | `-24` / `-27 LKFS` *(dialogue-gated)* | `±2.0 LU` | `-2.0 dBTP` | *Stock FFmpeg cannot certify dialogue-gated* |

*Pre-codec headroom rule:* Lossy AAC/Opus encoding adds `+0.5` to `+3.5 dB` intersample peak overshoot. Master at **`-1.5 dBTP`** for `>= 192 kbps` AAC/Opus and **`-2.5 dBTP`** for `<= 64 kbps` streams. For mono deliverables, evaluate `ebur128=peak=true:dualmono=true`.

### 4.2 Two-Pass `loudnorm` Linear Predicate & Branch B Fallback
Single-pass `loudnorm` runs a 3 s dynamic rider (pumping + wrong integrated target) and outputs **192,000 Hz**!
1. **Pass 1 (Measure):** `ffmpeg -i conditioned_48k.wav -af "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json" -f null -`
2. **Check the linear predicate:** `offset_tp = measured_tp + (target_i - measured_i) <= target_tp` AND `measured_lra <= target_lra` (default `LRA=7` rejects typical `8.5 LU` dialogue → use `LRA=11` or `15`).
3. **Branch A (headroom clears):** Run Pass 2 with `linear=true` + all 5 measured values + **`-ar 48000`**; assert output JSON reports `"normalization_type": "linear"`.
4. **Branch B (headroom exceeded):** Do NOT let Pass 2 silently revert to dynamic pumping. Apply static `volume=<target_i - measured_i>dB` followed by 4× oversampled `alimiter=limit=0.841:attack=5:release=50:asc=1:asc_level=0.5:level=disabled` (keep limiter GR `<= 2–4 dB`). For archival wide-dynamic music, lower `target_i` instead of limiting.

---

## 5. Click-Free Boundaries, Music Ducking & SFX Hierarchy

- **Micro-crossfades:**
  - Frame-locked zero-drift hard cuts: **`5 ms` `hsin`** per side (`afade=t=in:st=0:d=0.005:curve=hsin,afade=t=out:st=<dur-0.005>:d=0.005:curve=hsin`).
  - Overlapping audio-only joins: **`10–15 ms` `qsin`** (`acrossfade=d=0.010:o=1:c1=qsin:c2=qsin`).
  - Never use `exp` on speech cuts (`-47 dB` midpoint hole); reserve `exp` for `1.5–2.5 s` music outros ended cleanly on a musical phrase/bar.
- **Music Ducking (enforce `15–20 dB` final voice-over-music separation; `-32 LUFS` ST bed under `-14 LUFS` voice):**
  ```sh
  # Method A: Band-limited speech sidechain + 2.5 kHz presence carve + normalize=0
  [0:a]asplit=2[vo][vo_raw];
  [vo_raw]highpass=f=150,lowpass=f=3500[vo_sc];
  [1:a]equalizer=f=2500:t=q:w=1.0:g=-3,volume=-10dB[bed];
  [bed][vo_sc]sidechaincompress=threshold=0.015:ratio=10:attack=20:release=600:knee=4:detection=rms:link=average:makeup=1[ducked];
  [vo][ducked]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,
  aresample=192000:resampler=soxr:precision=28,alimiter=limit=0.841:attack=5:release=50:asc=1:level=disabled,aresample=48000:resampler=soxr:precision=28[aout]
  ```
  - Always set **`amix=...:dropout_transition=0:normalize=0`** (default `normalize=1` halves dialogue on 2 inputs and causes `+6 dB` surges when short SFX end!). `sidechaincompress` hard-caps `ratio` at `20`.
  - For cleaner lookahead ducking (`120 ms` attack, `300 ms` hold across `<400 ms` speech gaps, `500–800 ms` release), drive `volume=eval=frame` from Whisper word timestamps via `-/filter_complex <file>`.
- **SFX Hierarchy (anchored to `-14 LUFS` dialogue; shift `-2 LU` for `-16` podcasts):**
  - Dialogue: `-16..-14 LUFS` (peaks `-6..-3 dBFS`) · Impacts/booms: `-14 LUFS` momentary max (`<= -2 dBFS`, max 1 per reveal) · Stingers: `-16 LUFS` · Whooshes/risers: `-18 LUFS` (`<= -6 dBFS`, LPF `>12 kHz`) · Alerts/glitches: `-20 LUFS` (carve `1–4 kHz`) · Music solo: `-20..-18 LUFS` · Foley: `-22 LUFS` · UI clicks/pops: `-24 LUFS` (`<= -8 dBFS`) · Music under speech: `~ -32 LUFS` ST · Room tone: `-44..-40 LUFS`.
  - **SFX Sync Rule:** Measure transient attack time (first sample above `-30 dBFS` of peak) and start the SFX `attack` seconds *before* visual contact so the peak hits on the cut frame (or `10–20 ms` early; `>2 frames` lag feels noticeably late).
- **Clean-Trap Exemptions:** Skip NR on clean studio mics (`SNR >= 35 dB`); skip LRA checks when `duration < 60 s`; skip `aphasemeter` on mono streams; never force music beds into technical coding tutorials.
