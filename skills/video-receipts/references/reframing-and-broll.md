# Smart Reframing (16:9 ↔ 9:16), Scene Detection & B-Roll

Use this manual for **Repurpose / Reframe** tasks, multi-speaker podcast Shorts, shot-boundary analysis, and semantic B-roll insertion.

---

## 1. Aspect-Ratio Geometry & Even-Dimension Math

Static center-cropping loses **68.4%** of a 16:9 horizontal frame and routinely slices off-center speakers, two-person podcasts, or slides.

| Source → Target | Exact Crop | Even-Pixel Crop | Scale Factor | Notes |
| --- | --- | --- | ---: | --- |
| `1920×1080` → `9:16` (`1080×1920`) | `607.5 × 1080` | **`608 × 1080`** | `1.776×` up | `+0.082%` DAR error (prefer `608` over `606`) |
| `3840×2160` → `9:16` (`1080×1920`) | `1215.0 × 2160` | **`1216 × 2160`** | `0.888×` down | Only clean no-upscale vertical source |
| `1920×1080` → `4:5` (`1080×1350`) | `864 × 1080` | **`864 × 1080`** | `1.25×` up | Feed-optimal aspect |
| `1920×1080` → `1:1` (`1080×1080`) | `1080 × 1080` | **`1080 × 1080`** | `1.00×` | Exact native crop |
| `1920×1080` → **2-Speaker Stacked 9:16** | Two `1080×960` halves | Two **`960 × 854`** crops | **`1.125×`** up | Way sharper than `1.776×` single-speaker punch-in |

- **Framing coordinates on `1080×1920`:** Keep speaker eyes at `Y = 25–35%` (`y=480–672`), chin/mouth above `y=1248` (`>= 15%` margin), and captions inside `social_ads_strict` (`x:120–780, y:288–1248`) or `social_organic` (`x:90–900, y:250–1410`; TikTok organic `y<=1260`).
- **2-Speaker Stacked 9:16 Safe Placement:** Frame the lower speaker's eyes/chin in the **upper portion of the bottom half** (`y ≈ 1000–1248`) so TikTok/Reels bottom UI chrome (`y > 1260..1410`) does not cover their face, and place burned-in captions on the **center horizontal seam (`y ≈ 920–980`)**!

---

## 2. Subject Tracking, Active-Speaker Detection & Camera Smoothing

### 2.1 Recommended Detection Stack (Optional CV/ML; Log `GAP` if Absent)
- **Face detection (CPU-first, permissive license):** OpenCV **`FaceDetectorYN` (YuNet)** (`~10 ms` CPU, 5 landmarks) or MediaPipe **`blaze_face_full_range_sparse`** (up to 5 m). Avoid Haar Cascades (misses small faces) and BlazeFace Short-Range (`>2 m` fail). Note: Ultralytics YOLO is **AGPL-3.0** — keep optional and respect license.
- **Identity tracking:** ByteTrack (`track_high_thresh=0.25, match_thresh=0.8, track_buffer=30`).
- **Active Speaker Detection (multi-speaker podcasts):** Prefer compact cross-domain models (**Light-ASD**, **LR-ASD**, **LRX-ASD**, or TalkNet `pretrain_TalkSet.model` — **NOT** `pretrain_AVA.model`, which collapses on podcasts). CPU-only fallback: Silero VAD + MediaPipe inner-lip aspect ratio variance (`landmarks 13, 14, 78, 308` over rolling `0.4 s` window).

### 2.2 Eliminating Camera Jitter (Never Center Raw Frame-by-Frame!)
Raw per-frame face centering creates unwatchable shake and `75+ px` teleports on 2-frame detection dropouts.
1. **Optimal offline smoothing (Grundmann L1-Optimal LP via `scipy.optimize.linprog`):** Minimize weighted L1 velocity (`w1=10`), acceleration (`w2=1`), and jerk (`w3=100`) subject to hard face-clearance bounds `|p_t - x_t| <= max(0, (W_crop - W_face)/2 - m_safe)` in `600`-frame chunks → produces tripod-locked static shots + linear pans.
2. **Lightweight fallback:** Deadband + hysteresis (hold static until face drifts `> 8–10%` of crop width; stop pan at `4%`).
3. **7-Second Panning & Switching Rules:**
   - Target smooth pan speed `<= 14–20%` of `W_crop / s`; hard intra-shot cap `<= 50% W_crop / s`.
   - Hold/interpolate face dropouts `< 0.5 s` (`< 15 f` @ 30p) — **never snap to center on a dropout**.
   - **Hard-cut (0 frames)** on every shot boundary AND on speaker jumps `Δx > 0.75 * W_crop`.
4. **Podcast State Machine:** Speaker switch debounce `0.4–0.8 s`; minimum shot hold `2.0–3.0 s` (floor `1.5 s`); cut anticipation `0.15–0.30 s`; switch to **2-speaker vertical stack** during crosstalk `>= 0.5–1.0 s` or rapid banter (`>= 3` turns in `6–8 s`), and punch in on monologues `>= 5–8 s`. If required subjects exceed crop width (e.g., whiteboard + speaker), use blur-padding (`overlay_opacity=0.6`) rather than cropping off content.

### 2.3 Executing Dynamic Crops Safely in FFmpeg
- Always prepend **`setpts=PTS-STARTPTS,format=yuv444p`** before `sendcmd=f=trajectory.cmd,crop@cam=...:exact=1` (prevents `2 px` `yuv420p` chroma snap and trimmed-PTS offset bugs), then convert back to `format=yuv420p` *after* `scale`!
- Never inline huge piecewise `if(between(t,...))` expressions on the CLI (hits OS `ARG_MAX`) → write to a host-controlled script via `-/filter_complex <file>` (FFmpeg 7.0+; `-filter_complex_script <file>` on FFmpeg 6.x).
- **Never decode VFR files with `cv2.VideoCapture`** (multi-second timestamp drift) → conform CFR first or decode via PyAV / FFmpeg pipe.

---

## 3. Shot-Boundary Detection & Flash Suppression

| Detector | Best For | Calibrated Parameters | Known Blind Spot |
| --- | --- | --- | --- |
| **FFmpeg `scdet`** *(zero-dep)* | Fast hard cuts (`0–100` scale) | `scdet=threshold=10.0` (`8–14` range) | False-fires on single-frame camera flashes |
| **FFmpeg `select`** *(zero-dep)* | Frame extraction (`0–1` scale) | `select='gt(scene,0.35)'` (`0.25–0.40`) | Different scale from `scdet`! Also trips on flashes |
| **FFmpeg `blackdetect`** *(zero-dep)* | Fade-to-black chapter breaks | Override defaults (`d=2.0`) → `d=0.5:pic_th=0.90:pix_th=0.12` (crop letterbox first) | Trips on deliberate title cards (`YMAX >= 180`) |
| **PySceneDetect `AdaptiveDetector`** *(optional)* | High-F1 hard cuts | `adaptive_threshold=3.0, window_width=2, min_content_val=15.0` | Misses slow dissolves/fades |
| **PySceneDetect `HistogramDetector`** *(optional)* | Gradual dissolves & fades | `threshold=0.20, bins=128` | Lower precision on noisy web hard cuts |

- **Deterministic Flash Filter:** Compare frames `c - k` and `c + k` (`k = round(0.20 * fps)`) with 64-bit `pHash`; if Hamming distance `<= 10`, reject the cut as a flash/strobe, not a scene change.

---

## 4. Semantic B-Roll Matching, A-Roll Protection & `zoompan` Fix

- **Indexing B-roll folders:** `probe` (check rotation & VFR!) → sample 3 keyframes (`15% / 50% / 85%`, never `t=0`) → deduplicate with 64-bit `pHash` (`<= 5` duplicate, `<= 10` same cluster, `>= 16` distinct). When using embeddings, prefer **SigLIP / SigLIP 2** calibrated logits (`z > 0` allows rejecting all irrelevant B-roll) over raw CLIP cosine (`0.28–0.34` modality gap).
- **A-Roll Protection Mask (DO NOT cover A-roll with B-roll when active):**
  - Opening `2–3 s` hook (establish speaker/context first).
  - High on-screen text density (slides, code, charts, UI demos) or active screen transitions.
  - Speaker holding/pointing at a physical prop or deictic cues (*"look right here"*, *"this button"*) ± `2 s`.
- **B-Roll Pacing Guardrails:** Typical insert `1.5–5.0 s` (short-form; `1.0 s` minimum quick product-proof flash) / `3–8 s` (long-form); never reuse the same B-roll clip in short-form (`>= 180 s` cooldown in long-form); reject `<1080 px` landscape B-roll scaled into 9:16; use exact rational speed ramps `setpts=PTS/S` (never `0.333*PTS`, which drifts `1.2 s/hr`), chaining `atempo` within `[0.5, 2.0]` (or `-an` for silent B-roll).
- **Fixing FFmpeg `zoompan` Wobble, Stretch & JPEG Color-Range Bugs (Trac #4298):**
  - `vf_zoompan.c` truncates `x, y, w, h` to integers AND masks even offsets on `yuv420p` (causing choppy backward jitter), AND silently stretches any still whose aspect ratio differs from `s=`!
  - **CRITICAL format-negotiation trap:** Placing `format=yuv444p` *before* `scale=...` lets FFmpeg's filter-format negotiator collapse `scale`'s output straight back to `yuv420p` before `zoompan`! Additionally, still JPEGs decode as full-range BT.601 (`yuvj420p`) and MUST be matrix/range converted before tagging Rec.709 `range=tv`.
  - **Required Fix (always verify via `video.py lint-cmd`):**
    1. Convert JPEG full-range BT.601 → BT.709 limited (or process in `rgb24`), scale & pre-crop `4×` to exact target aspect ratio, and place **`format=yuv444p` (or `rgb24`) AFTER `crop` and IMMEDIATELY BEFORE `zoompan`**.
    2. Never combine `-loop 1` with `zoompan d > 1` (multiplies duration infinitely!).
    3. Convert back to limited Rec.709 `yuv420p` after `zoompan`:
    ```sh
    # Smooth 5 s Ken Burns zoom on any still JPEG/PNG -> 1080x1920 30 fps (zero stretch, zero jitter, accurate Rec.709)
    ffmpeg -nostdin -y -protocol_whitelist file -i photo.jpg -vf \
      "zscale=min=smpte170m:rin=full:m=709:r=limited,\
       scale=4320:7680:force_original_aspect_ratio=increase,crop=4320:7680,format=yuv444p,\
       zoompan=z='1+0.12*(1-cos(PI*min(on,149)/149))/2':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=150:s=1080x1920:fps=30,\
       setsar=1,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,format=yuv420p" \
      -c:v libx264 -crf 18 -g 60 -pix_fmt yuv420p -movflags +faststart kb_out.mp4
    ```
