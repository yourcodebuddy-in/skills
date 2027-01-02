# Programmatic Motion Graphics, Screen Demos & Alpha Compositing

Use this manual for **Motion / Demo / Composite** tasks across HyperFrames, Remotion, Motion Canvas, Manim, Lottie, and native FFmpeg overlays.

---

## 1. Engine Selection Matrix (Tool-Agnostic Routing)

Choose the simplest deterministic engine for the job — do not spin up Chromium when native FFmpeg or Manim fits better:

| Engine | Substrate | Determinism | License Note | Best Fit | Key Traps |
| --- | --- | --- | --- | --- | --- |
| **HyperFrames** | HTML/CSS + paused GSAP (`window.__timelines`) + Chrome → FFmpeg | Paused timeline seek | **Apache-2.0** | Agent-authored promos, landing-page ports, GSAP/Three.js motion, transparent overlays | Wall-clock `setTimeout`/CSS transitions break seek; early `0.x` `<video>` CSS edge cases |
| **Remotion** | React/TSX pure `useCurrentFrame()` + Chrome → FFmpeg | Architecture-enforced | Source-available (free ≤3 headcount; paid >3) | Commercial SaaS demos, React UI replicas, Lambda scale renders | License headcount trigger; CSS animations flicker; ban `Math.random()`/`Date.now()` (use seeded PRNG) |
| **Motion Canvas / Revideo** | TS generators (`yield*`) → Canvas 2D | Generator stepping | **MIT** | Algorithmic / technical architecture diagrams | No arbitrary HTML/CSS; upstream MC stale |
| **Manim CE** | Python `Scene` + Cairo/Pango (no Chromium) | Strictly deterministic | **MIT** | STEM math, proofs, equations, geometry | Awkward for SaaS CSS layouts; stick to `--renderer=cairo` on CPU containers |
| **Lottie / dotLottie** | JSON / `.lottie` (ThorVG C++/WASM) | Deterministic frame seek | **MIT** | Reusable vector UI icons/badges embedded into larger comps | No audio/video playback; AE expressions break cross-player |
| **Native FFmpeg** | `ass` (`alpha=1`), `drawtext`, `overlay` | Strictly deterministic | LGPL/GPL | Captions, alpha compositing, audio muxing, final master encode | No CSS layout; `libass` lacks color emoji |

*Hybrid pattern:* Render math plates in Manim or vector micro-icons in Lottie/HTML as transparent intermediates, then composite cleanly onto live footage in FFmpeg.

---

## 2. Transparent Alpha Intermediates & Compositing Recipes

| Intermediate | PixFmt / Chroma | Alpha | ~10 s @ 1080p30 | Critical Rules |
| --- | --- | --- | ---: | --- |
| **ProRes 4444 (`.mov`, `prores_ks`)** | `yuva444p10le` | Lossless `<=16-bit` | ~475 MB | Pass `-profile:v 4 -vendor apl0 -alpha_bits 16`; omitting `yuva*` drops alpha silently |
| **WebM VP9 Alpha (`.webm`, `libvpx-vp9`)** | `yuva420p` (4:2:0) | Lossy 8-bit straight | ~6–19 MB | Pass `-b:v 0 -auto-alt-ref 0 -metadata:s:v:0 alpha_mode=1`; **MUST pass `-c:v libvpx-vp9` BEFORE `-i` on decode** (default decoder drops alpha!) |
| **RGBA PNG Seq / PNG-in-MOV** | `rgba` (4:4:4) | Lossless 8/16-bit straight | ~44–732 MB | Put `-framerate` BEFORE `-i` (else defaults to `25 fps`); lossless & portable |

### Critical Alpha & Overlay Traps (Verified on FFmpeg 8.0.1)
1. **No `alpha=auto`:** `overlay` `alpha` accepts ONLY `straight` (default) or `premultiplied`.
2. **FFmpeg Ticket #9750 (`+16` luma lift):** Using `overlay=alpha=premultiplied` with default `format=yuv420` adds `+16` TV-range black across the whole base frame! **Always force `format=rgb`** (or convert upstream via `format=rgba,unpremultiply=inplace=1`).
3. **Default `eof_action=repeat`:** Freezes the overlay's last frame forever when shorter than the base video! Always pass **`eof_action=pass:repeatlast=0`** (or `shortest=1` for infinite loops).
4. **Spatial blur/scale/rotate halos on straight alpha:** Wrap spatial filters on transparent plates with `premultiply=inplace=1` → filter → `unpremultiply=inplace=1`; use `pad=...:color=black@0` and `rotate=...:fillcolor=none`.

**Verified Straight-Alpha Composite onto Live Footage → BT.709 Master (avoids untagged BT.601 color shift & A/V PTS desync):**
```sh
# Explicit zscale=min=709:rin=limited -> planar gbrp on [bg] prevents libswscale BT.601 shift on untagged HD sources!
# Omit asymmetric [0:V:0]setpts=PTS-STARTPTS when stream-copying audio (-c:a copy); rely on -avoid_negative_ts make_zero.
ffmpeg -nostdin -y -protocol_whitelist file -i live.mp4 -protocol_whitelist file -i overlay.mov -filter_complex \
  "[0:V:0]zscale=min=709:rin=limited,format=gbrp[bg];[1:V:0]format=rgba,setpts=PTS-STARTPTS+3.5/TB[fg];\
   [bg][fg]overlay=x=0:y=0:format=rgb:alpha=straight:eof_action=pass:repeatlast=0,\
   zscale=min=gbr:rin=full:m=709:r=limited:f=lanczos:d=error_diffusion,setsar=1,\
   setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv,format=yuv420p[outv]" \
  -map "[outv]" -map 0:a:0? -c:v libx264 -crf 18 -preset slow -g 60 -profile:v high -c:a copy \
  -avoid_negative_ts make_zero -movflags +faststart out.mp4
```

*(For ProRes 4444 export from PNG sequence: `-framerate 30 -start_number 0 -i frame_%05d.png -c:v prores_ks -profile:v 4 -vendor apl0 -pix_fmt yuva444p10le -alpha_bits 16 out.mov`. For VP9 alpha decode: `-c:v libvpx-vp9 -i bug.webm`. Verify transparent intermediates with `video.py verify --allow-alpha --allow-no-audio`.)*

- **Integer-FPS Overlay → NTSC Fractional Live Footage (`29.97` / `23.976`):** Remotion/HyperFrames/Manim default to integer `30` or `24` fps. Compositing an integer `30 fps` plate directly onto `29.97 fps` (`30000/1001`) live footage drifts **`3.6 s/hr`**! Render the plate at the exact fractional frame rate (`30000/1001` or `24000/1001`) or conform its timestamps (`setpts=PTS*1001/1000`) before `overlay`.

---

## 3. Motion Design Craft Rules (Anti-"AI Slop" Motion)

- **Representative-first gate:** Before generating 10+ motion cards/lower-thirds, render **1 representative card** at settled frame, verify layout/contrast/safe-zone, and lock the visual tokens.
- **Four Motion Personalities:** Pick 1 signature curve for ~80% of moves (`Playful` / `Premium` / `Corporate` / `Energetic`) and 3 duration tiers.
- **Directional & Role-Based Timing Table:**

| Element Role | Duration | Curve / Spring (`m=1`) | Overshoot / Guardrail |
| --- | --- | --- | --- |
| **Hero entrance** | `350–500 ms` | `cubic-bezier(0.05, 0.7, 0.1, 1)` / `expo.out` / spring `k=380, c=31.2 (ζ=0.80)` | `<= 1.5%` subtle settle |
| **Permanent exit** | **`200–250 ms`** *(30–50% faster than enter)* | `cubic-bezier(0.3, 0, 0.8, 0.15)` / `power3.in` | **Strict `0%` overshoot**, no springs |
| **UI pop / badge / keycap** | `150–300 ms` | `back.out(1.0–1.4)` / spring `k=250, c=24 (ζ=0.76)` | `2.5–7%` (**NOT** default GSAP `1.7016` = 10%!) |
| **Opacity / Color / Blur** | `110–300 ms` | Critically damped `ζ=1.00` (`k=1600, c=80`) | **Strict `0%` overshoot** |
| **Camera pan / zoom** | `400–750 ms` | `power2.inOut` / `cubic-bezier(0.4, 0.14, 0.3, 1)` | `ζ=0.90–0.92`, zero bounce |
| **Lower thirds** | In `300–500 ms` · Hold **`4–7 s`** · Out `250–400 ms` | Critically damped `ζ=1.00` | Max 2 lines; secondary `50–65%` size; `>=24–32 px` @1080p |

- **Choreography Guardrails:**
  - **1/3 rules:** Max `1/3` of elements moving simultaneously; overlap next stagger at `30–50%` of predecessor; **total headline stagger reveal `<= 500–800 ms`** (switch char → word stagger past ~16 chars).
  - **Beat grid:** Compute `round(i * fps * 60 / BPM)` directly (never accumulate rounded per-beat frame deltas, which drifts off the soundtrack).
  - **Clean Trap:** Linear easing IS correct for continuous progress bars, scrubbers, spinners, and marquees.

---

## 4. SaaS Screen Demos & Headless Sandbox Hardening

- **Real-Capture-First Rule:** Never hand-fake mock UI grids when a real app exists. Capture at native Retina/HiDPI (`libx264rgb -qp 0` or `yuv444p` intermediate) and anonymize/redact PII before capture.
- **Avoiding 4:2:0 Chroma Bleed & Ringing:** Keep RGB/4:4:4 through editing/compositing and downconvert to BT.709 `yuv420p` **once** at final delivery.
  - Fractional Retina downscale (e.g., `2880×1800 → 1080p`): **Mitchell-Netravali** `scale=1920:1080:flags=bicubic+accurate_rnd+full_chroma_int:param0=0.3333:param1=0.3333:out_color_matrix=bt709:out_range=tv` (`1.8%` ringing vs Lanczos's `9.4%` on thin UI text).
  - Exact `2× → 1×` downscale (`4K → 1080p`): **`flags=area`** (`0%` ringing), followed by explicit BT.709 `zscale`/`setparams`.
- **Headless Chromium Sandbox Traps:**
  - **macOS Display-P3 color shift:** Always pass **`--force-color-profile=srgb`** to Chromium on macOS/wide-gamut displays so rendered hex brand colors match Rec.709/sRGB instead of shifting saturated reds/greens.
  - **Webfont FOUT/FOIT (blank frames):** Bundle `.woff2`/`.ttf` locally and explicitly `await document.fonts.load(...)` + verify `document.fonts.check(...)` before capturing frame 0. Never rely on online Google Fonts inside offline sandboxes.
  - **Transparent PNG capture:** Set BOTH `html, body { background: transparent !important; }` AND CDP `Emulation.setDefaultBackgroundColorOverride` (`omitBackground: true`).
  - **Docker `/dev/shm` & WebGL:** Mount `--shm-size=2g`, cap concurrent tabs, and use `--use-gl=angle --use-angle=swiftshader-webgl --enable-unsafe-swiftshader` on CPU containers when WebGL is needed (bare `--disable-gpu` kills WebGL completely).
  - **Determinism proof:** Render twice and compare `ffmpeg -i out.mp4 -f framemd5 -` when debugging flicker/nondeterminism; `video.py verify` automatically flags unloaded solid-white spans (`BLANK_WHITE_FRAME_RENDER`) and you can also scan with `signalstats` (`YMAX - YMIN < 5`).
