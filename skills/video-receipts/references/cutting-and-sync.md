# Speech Alignment, Semantic Cutting & Multi-Track Sync

Use this manual for **Cut & Finish** and **Multi-Track / Sync** tasks on talking-head, interview, podcast, course, and tutorial footage.

---

## 1. Two-Layer "Video DOM" Perception & Aligner Routing

Never read raw multi-thousand-word JSON dumps or dozens of frames blindly:
1. **Layer 1 (Always load):** Compact phrase-level transcript (`takes_packed.md`, ~10–15 KB) split on `>=0.5 s` pauses or speaker turns, showing word-level timestamps and audio events (`(laughs)`, `(sighs)`, `(applause)`).
2. **Layer 2 (On demand at decision points):** Extract timecoded filmstrip + waveform contact sheets ONLY around ambiguous cuts, retakes, or laughs (`video.py contact-sheet`).

### Forced Aligner Selection & Gotchas

| Engine | Local / Cloud | Typical Word Accuracy | Filler & Event Handling | Critical Gotchas |
| --- | --- | --- | --- | --- |
| **WhisperX** (`wav2vec2`) | Local (BSD-2) | ~35–55 ms MAE | Drops `"um"`/`"uh"` (inherits Whisper) | Skips/interpolates numerals & currency (`"2014"`, `"$50"`) unless normalized to words before `align()`; CTranslate2 has no Metal GPU on Mac |
| **CrisperWhisper** | Local weights (NC!) / API | ~30–41 ms MAE | Preserves `"um"`/`"uh"` & stutters | **Weights are Non-Commercial license** — verify license before commercial jobs |
| **MFA (Montreal Forced Aligner)** | Local (MIT) | ~10–35 ms MAE | Explicit inter-word silences | **OOV disappearance trap:** Acronyms/brand names (`"AI"`, `"OAuth"`) absent from dictionary vanish silently — guard by checking if Whisper chunk end exceeds last MFA word end by `>200 ms` |
| **`whisper.cpp`** | Local (MIT, Metal) | Token-emission (`t_dtw`) | Drops fillers | **`--dtw` silently outputs `t_dtw = -1`** unless flash attention is disabled (`-nfa`) |
| **ElevenLabs Scribe v2** | Cloud API (paid) | ~32–36 ms MAE | Native verbatim + `(laughs)`/`(sighs)` | Requires explicit user spend & privacy consent (raw audio leaves machine) |
| **Stock Whisper `large-v3`** | Local (MIT) | ~120–150 ms MAE (early bias) | Drops fillers (~6% recall) | Never cut tight without `+140 ms` bias correction or `180–200 ms` padding |

---

## 2. Anti-Chop Phonetics, Adaptive Noise-Floor & Pause Rules

### 2.1 Asymmetric Padding Formula (Never Slice Plosives or Sibilants)
Voiceless plosives (`/p, t, k/`) carry `60–100 ms` VOT; sentence-final sibilants (`/s, ʃ, f/`) decay over `60–120 ms`. Always pad asymmetrically — more breathing room *after* a word than *before* it:

$$t_{\text{in}} = w_{\text{first}}.\text{start} - (\text{pad}_{\text{pre}} + \text{MAE}_{\text{align}}), \qquad t_{\text{out}} = w_{\text{last}}.\text{end} + (\text{pad}_{\text{post}} + \text{MAE}_{\text{align}})$$

| Preset | `pad_pre` (before word) | `pad_post` (after word) | `min_cut` (min gap removed) | `min_clip` (min kept island) |
| --- | ---: | ---: | ---: | ---: |
| **Short-Form Crisp** | `50–70 ms` | `80–100 ms` | `120 ms` | `250 ms` |
| **Natural Default** | `70–90 ms` | `120–150 ms` | `150 ms` | `350 ms` |
| **Podcast Relaxed** | `100 ms` | `180 ms` | `200 ms` | `400 ms` |

Add `+25 ms` `pad_pre` on `/p, t, k, f, θ, h/` onsets and `+30 ms` `pad_post` on `/s, z, ʃ, ʒ/` codas. Widen both pads by `20–40 ms` when using attention-only aligners.

### 2.2 Adaptive Noise-Floor Calibration (Never Hard-Code `-35 dB`)
Fixed `-35 dB` silence gates clip quiet speakers and miss gaps completely in `-36 dBFS` HVAC rooms.
1. Measure 0.5 s window RMS across the clip; compute **10th percentile `F`** (room tone) and **90th percentile `S`** (speech).
2. Set silence floor = **`F + 6 dB`** and laugh/reaction protection floor = **`F + 10 dB`**.
3. **Low-Dynamic-Range Guard:** If **`S − F < 8 dB`** (noisy outdoor/lav/DJI mic), **refuse energy-based silence/laugh cutting** and switch strictly to word-timestamp alignment.

### 2.3 Pause, Breath, Laughter & Speech-Integrity Guards
- **`< 200 ms`:** Never cut (stop closures and natural conversational turn gaps).
- **`300–600 ms`:** Natural intra-sentence rhythm — keep or gently tighten to `100–200 ms` on rapid short-form.
- **`600–1,200 ms`:** Rhetorical or comedic payoff beat — soft-clamp to `450–700 ms` over room tone, never delete to zero.
- **`> 1,200 ms` (`> 800 ms` short-form):** Dead air → tighten to `250–450 ms` (`150–250 ms` short-form), preserving room tone (never digital zero).
- **Laughter & non-verbals:** Hard-protect full span + **`200 ms` tail**.
- **Stretched-word smoke alarm:** Any aligned word lasting **`>= 1.0 s`** signals a hidden pause, flub, collapsed full retake, *or* an intentionally drawn-out word (*"slooop"*). Re-inspect an isolated window around that word before cutting.
- **Script-vs-voice reconciliation:** When a written script is supplied, flag `not_said`, `not_in_script`, and **`opposite`** divergences (added/dropped `"not"`). Always cut to spoken truth unless the user records a pickup.
- **Never re-snap human edits:** Once a user manually drags/approves a keep boundary, preserve it verbatim.

### 2.4 Multi-Take Deduplication
- Scan lookahead windows of `1–6` utterances (within `<= 90 s`): flag candidate retakes when normalized leading-prefix similarity `>= 0.75` (`>= 3` tokens) or local alignment `>= 0.65`, or explicit retract markers (*"scratch that"*, *"hold on, let me redo"* — avoid matching standalone *"again"* blindly!).
- **Rhetorical-Emphasis Clean Trap:** Do **not** merge deliberate repetition (*"This matters. It really matters."*) when both clauses are `<= 6` words, gap `< 0.8 s`, clause 1 has terminal falling pitch, and clause 2 adds an intensifier.
- Score takes on: completion (`0.35`), fluency/zero fillers (`0.25`), energy (`0.15`), recency (`0.15`), pacing (`0.10`).
- **Inverse-cut QA option:** Before final delivery on aggressive cuts, optionally export/list **only the removed spans** so the user can verify no laugh, punchline, or key clause was lost.

---

## 3. Zero-Drift Frame-Accurate Cutting & Split Edits (J/L Cuts)

### 3.1 Why `-c copy` and Float Timestamps Drift
Across 50 jump cuts at 30 fps / 48 kHz:
- Re-encoding each cut to AAC independently adds `1,024–2,112` priming samples per cut → **1.07–2.39 seconds of cumulative drift**.
- Floor-truncating frame times loses `0.5` frame/cut → **833 ms drift**.

**Zero-Drift Cutting Rules:**
1. Conform source to CFR first (`video_track_timescale 90000` or `30000`/`24000`).
2. Snap all cut boundaries to **exact integer frames** (and 5-frame Bresenham audio cadence `8,008` samples / 5 frames at `29.97` / 48 kHz).
3. Always reset timestamps (`setpts=PTS-STARTPTS`, `asetpts=PTS-STARTPTS`) on every `trim`/`atrim` segment.
4. Keep intermediates in **uncompressed PCM (`pcm_s24le`)**; batch `> 30` cuts into intermediate lossless segments (`ffv1`/`prores_ks`) via `-/filter_complex <file>` (FFmpeg 7.0+; `-filter_complex_script` on 6.x — avoids `ARG_MAX` and filtergraph deadlocks); encode AAC **once** at final mux.
5. Apply click-free **`5 ms` `hsin` non-overlapping edge fades** on every hard cut (`afade=t=in:st=0:d=0.005:curve=hsin,afade=t=out:st=<dur-0.005>:d=0.005:curve=hsin`) to keep 1:1 video/audio duration parity (`-74` to `-98 dB` click suppression at 5–15 ms). Never use `select` filter for cutting (desyncs audio).
6. **Input seek trap:** `-ss` before `-i` is fast and frame-accurate when re-encoding, and resets PTS to `0` — therefore use `-t <duration>` (or put `-to` before `-i` as well), never mix `-t` + `-to`.

### 3.2 Split-Edit (J-Cut / L-Cut) Offsets & FFmpeg Graph
- **Dialogue J-cut:** `83–333 ms` (verify outgoing speaker's mouth is closed).
- **Scene bridge J-cut:** `500–1,500 ms` (skip in `<15 s` sound-off paid ads).
- **Reaction / B-roll L-cut:** `500–1,500 ms` (dialogue reaction) or `1,500–4,500 ms` (B-roll cutaway; never double room tone).
- **FFmpeg J-cut audio mix (always `normalize=0`, equal-power `qsin` on overlapping joins, sample-exact `<samples>S:all=1` delay for any channel count & NTSC exactness):**
  ```sh
  # Example: 4.84 s at 48 kHz = 232,320 samples (use 10 ms qsin on overlapping audio crossfades; reserve hsin for non-overlapping hard cuts)
  [0:a]atrim=start=0:end=4.85,asetpts=PTS-STARTPTS,afade=t=out:st=4.84:d=0.01:curve=qsin[a0];
  [1:a]atrim=start=1.84:end=10.0,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.01:curve=qsin,adelay=232320S:all=1[a1];
  [a0][a1]amix=inputs=2:duration=longest:dropout_transition=0:normalize=0[aout]
  ```

---

## 4. Multi-Camera, External Mic & Screen+Webcam Sync

- **Lip-Sync Ceilings (ITU-R BT.1359-1 / EBU R37):** Humans notice **early audio ~2.8× faster than late audio**. Target **`±15–20 ms`**; Warn outside `[-60 ms, +40 ms]`; **Blocker** outside `[-125 ms, +90 ms]` (hard acceptability `-185 ms / +90 ms`).
- **Clock Drift Reality (`1 ppm = 3.6 ms/hr`):** Typical USB mics / DSLRs drift `20–50 ppm` (`72–180 ms/hr`), breaching EBU R37 `40 ms` in **13–33 minutes**.
  - Estimate offset (`tau_0`) and linear slope (`alpha`) using multi-window bandpass (`300–3400 Hz`) GCC-PHAT + robust Huber regression (`>= 3` windows with peak-to-MAD SNR `>= 8.0`) when `numpy`/`scipy` are installed; otherwise log `GAP` for long-take acoustic drift.
  - **CRITICAL FFmpeg `asetrate` Trap (verified locally on FFmpeg 8.0.1):** `asetrate`'s `sample_rate` is an **integer (`AV_OPT_TYPE_INT`)**, quantizing corrections to `20.83 ppm` steps at 48 kHz (`<10.4 ppm` does nothing!). For sub-20 ppm drift correction, resample with floating-point `soxr`/`scipy` or `sox speed`, not `asetrate`.
- **Screen + Webcam (PiP) Rules:** Conform both inputs to identical CFR, `setsar=1`, `yuv420p`, `setpts=PTS-STARTPTS`; scale webcam inset to even pixels (`420:-2`); always pass **`eof_action=pass:repeatlast=0`** on `overlay` so a shorter webcam never freezes forever; use flat additive `enable='between(t,a,b)+between(t,c,d)'` (avoid nested `if()`).
