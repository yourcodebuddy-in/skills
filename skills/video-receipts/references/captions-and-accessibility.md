# Captions, Typography, Localization (CJK/RTL) & Accessibility

Use this manual for **Audio & Captions / i18n**, **Repurpose / Reframe**, and WCAG 2.2 media accessibility checks.

---

## 1. Per-Cue Readability, CPL & Duration Standards

Always evaluate **per cue** (average CPS masks `30+ CPS` spikes!). Visible character count `C` includes spaces and punctuation, excludes `\n`/`\N`, tags (`<i>`, `{...}`), and Unicode `Cf` format controls (`U+200F`). For `ja`/`ko`, full-width glyphs count `1.0` and half-width Latin/spaces count `0.5`.

| Language / Profile | Max CPL | Max Lines | Adult Max CPS | Kids / Strict CPS | Min Duration | Max Duration |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **English (16:9 Netflix/Broadcast)** | `42` | `2` | `20 CPS` | `17 CPS` | `833 ms` (`5/6 s`) | `7.0 s` |
| **DE / PL / HE / VI / EL / SK** | `42` | `2` | `17 CPS` | `13 CPS` | `833 ms` | `7.0 s` |
| **Arabic (`ar`)** | `42` | `2` | `20 CPS` (`23` SDH) | `17 CPS` | `833 ms` | `7.0 s` |
| **Hindi / Indic (`hi`)** | `42` | `2` | `22 CPS` | `18 CPS` | `833 ms` | `7.0 s` |
| **Korean (`ko`, weighted)** | `16` | `2` | `12 CPS` | `9 CPS` | `833 ms` | `7.0 s` |
| **Chinese (`zh`)** | `16` (`18` SDH) | `2` | `9 CPS` | `7 CPS` | `833 ms` | `7.0 s` |
| **Japanese (`ja`)** | `13` horiz (`11` vert) | `2` | `4 CPS` (`7` SDH) | N/A | `500 ms` | `7.0 s` |
| **9:16 Social Phrase Burn-In** | `16–18` (`paid-ad-ugc`) / `18–22` (`vertical-short`) @ `≥67 px` | `1–2` (`3–5` words) | `17–22 CPS` | N/A | `700 ms` | `4.0 s` |
| **9:16 Social Kinetic Word** | `<16` (`1–3` words) | `1` | Speech onset | N/A | `300 ms` *(avoid `<150 ms` flash)* | `1.2 s` |

---

## 2. Rational Frame Timing, Gap Chaining & Shot-Cut Snapping

Compute frame indices with exact `fractions.Fraction` (`24000/1001`, `30000/1001`, `60000/1001`) — treating `29.97` as `30` drifts `3.6 s/hr`.

- **Universal minimum inter-cue gap:** Fixed **`2 frames`** at every frame rate (`83.4 ms @ 23.976`, `66.7 ms @ 29.97`, `33.3 ms @ 60`).
- **Half-second band `H`:** `12 f` (`@23.976/24/25`), `15 f` (`@29.97/30`), `25 f` (`@50`), `30 f` (`@59.94/60`).
- **Forbidden flicker gap band (`3 .. H-1` frames):** Close ("chain") to exactly `2 frames` or widen to `>= 0.5 s`.
- **Shot-change (`T_cut`) rules:**
  - Speech starting in `[T_cut, T_cut + H)` → snap `in` to `T_cut`.
  - Speech ending in `(T_cut - H, T_cut)` → snap `out` to `T_cut - 2f`.
  - Crossing an intra-scene cut is legal ONLY if `in <= T_cut - H` AND `out >= T_cut + H` (otherwise end cleanly before the cut at `out == T_cut - 2f`). Never straddle a cut by `1..(H-1)` frames.
- **Format delimiters & WCAG SC 1.2.2 SDH:** SRT uses comma milliseconds (`00:00:01,500`); WebVTT uses dot milliseconds (`00:00:01.500`) and starts with `WEBVTT`. For accessible SDH/CC (WCAG SC 1.2.2), include meaningful non-speech cues (`[music]`, `[laughter]`, `[applause]`) and speaker tags when off-screen.
- **Line breaking & dual speaker:** Break after punctuation → before conjunctions → before prepositions. Never split article+noun, first+last name, aux/negation+verb, or prep+object. Prefer bottom-heavy pyramid; emit explicit `\N` in ASS because `libass` does **not** implement `WrapStyle: 3` (`\q3` silently falls back to `\q0`). Dual speakers go on separate lines (`-Text` with no space after hyphen in Netflix EN/HI/ZH).

---

## 3. Multi-Script Localization (CJK, RTL, Indic) & Text Expansion

- **CJK *kinsoku shori*:** Never start a line with `。、，！？）」』】》ぁぃぅぇぉゃゅょっーァィゥェォャュョッ・：；々〕〉｝］`; never end a line with `（「『【《〔〈｛［`. Never use `U+22EF` (`⋯`) in Chinese (use `U+2026` `…`). In Netflix `zh`, `、` is allowed mid-list only; forbid sentence-ending `。`.
- **RTL & Indic shaping (`libass`):**
  - Always set `Encoding: -1` in ASS `[V4+ Styles]`.
  - Guard RTL punctuation with `U+200F` (RLM); **never place `{...}` override tags mid-Arabic word or mid-Devanagari cluster** (breaks HarfBuzz shaping); emit explicit `\N` (avoids `libass` BiDi-before-soft-wrap bugs).
  - Verify target fonts carry all codepoints (`video.py lint-subs --fontsdir <dir>` checks OpenType `cmap` for missing `gid=0` tofu boxes) AND avoid mixing fonts inside a combining-mark cluster. Note `libass` cannot render color emoji bitmaps/COLR.
- **Localization expansion budget:** Short UI/title strings (`1–20` chars) expand **`180–300%`** in German/Finnish/French; running subtitles expand `15–35%` (`de`/`nl`/`fi`/`pt`/`ar`/`fr`/`es`). Author English master captions at `<= 12.5–15 CPS` when localizing later.
- **Two-layer script pattern:** Keep `spoken` (phonetic TTS spelling) separate from `display` (exact brand/acronym spelling for captions) so ASR/TTS pronunciation hacks never leak into viewer subtitles.

---

## 4. Open vs. Closed Captions, `libass` & WCAG 2.2 Contrast

### 4.1 Open (Burned-In) vs. Sidecar (Closed) Routing & Profile-Scoped Safe Zones
- **Web, YouTube long-form, courses, OTT, broadcast:** Deliver user-toggleable **sidecar closed captions** (`.srt` + `.vtt`, or CEA-708/IMSC1 where required). Do **not** burn full dialogue onto 16:9 tutorials/long-form (redundancy + blocks viewer accessibility styling).
- **Muted-autoplay vertical social (`vertical-short`, `paid-ad-ugc`):** Burned-in open captions inside the profile's safe zone are standard (Clean Trap — do not fail burned-in captions on vertical social profiles!).
- **Strict profile-scoped safe zones:** `vertical-short` enforces `social_organic` (`x:[90,900], y:[250,1410]` @ `1080×1920`; note TikTok organic in-feed chrome climbs to `y=1260` / `x=780` at `y≥840`); only `paid-ad-ugc` enforces `social_ads_strict` (`x:[120,780], y:[288,1248]`). If captions pass the declared `vertical-short` (`social_organic`) safe zone, do **not** run `paid-ad-ugc` and escalate its tighter boundary into a finding or `BLOCKED` gate.

### 4.2 WCAG 2.2 Contrast Over Moving Video (SC 1.4.3)
- Targets: **`4.5:1`** normal text (`3.0:1` large text `>= 18 pt / 24 CSS px` or `>= 14 pt bold / 18.67 CSS px`). On a 390 pt portrait phone, 16:9 subtitles shrink to ~10.3 pt → strictly **4.5:1**.
- **50% black box (`&H80000000`) over bright white (`#FFFFFF`) video = `3.98:1` → FAILS WCAG AA!**
- Minimum black box opacity over `#FFFFFF` for `4.5:1`: `#FFFFFF` text needs **`53.5%` (`&H76`)** sRGB (`81.7%` linear-light HDR); yellow `#FFFF00` needs `55.4%`; cyan `59.5%`.
- **Safe default:** **`75–85%` black box (`&H40000000`–`&H26000000`)** (`10.4:1–15.1:1` sRGB), or pure-black `3–4 px` opaque outline (`BorderStyle=1`, verify `OutlineColour` alpha is opaque!). **Drop shadow alone FAILS WCAG 1.4.3.**
- **Font size floor (BBC proportional rule for subtitles):** `6.25%` of video height on 16:9 (`67.5 px` @ 1080p) and `3.5%` of height on 9:16 (`67.2 px` @ 1080×1920). *(Distinct from lower-thirds/SaaS UI callouts, which sit at `24–32 px` @ 1080p.)*

### 4.3 Verified `libass` & FFmpeg Filter Rules (Verified on FFmpeg 8.0.1)
- Always declare `PlayResX`, `PlayResY`, `ScaledBorderAndShadow: yes`, `YCbCr Matrix: TV.709` in ASS headers (omitting `PlayRes` defaults to `384×288`!).
- ASS colors use **`&HAABBGGRR`** (`00` = opaque, `FF` = transparent; BGR byte order!). Karaoke `\k`/`\kf` uses **centiseconds**; `\t` uses **milliseconds**.
- `BorderStyle=3` fills per-line box from **`OutlineColour`** (`Outline=0` drops the box!; keep `Outline <= 6` or use `BorderStyle=4` in `libass` to avoid double-alpha dark seams where adjacent semi-transparent line boxes overlap).
- **Verified FFmpeg 8.0.1 filter rules:**
  - `subtitles=` has **NO `shaping` option** — passing `subtitles=...:shaping=complex` **crashes FFmpeg**! Convert SRT→ASS and use **`ass=filename='subs.ass':fontsdir='fonts':shaping=complex`** for RTL/Indic/complex scripts.
  - Both `ass` and `subtitles` support native **`alpha=1`** (render onto `color=c=black@0,format=rgba` for clean transparent subtitle plates without 2-pass mask hacks).
  - Always stage subtitle and font paths under safe alphanumeric aliases inside `work_dir` (`cwd=work_dir`) to avoid 3-level filtergraph escaping and Windows drive-colon breaks. Never use variable fonts in FFmpeg (`libass`/FreeType renders default weight only).

---

## 5. Photosensitivity (WCAG 2.2 SC 2.3.1) & Audio Description

- **Three Flashes or Below Threshold:** Flag `> 3` opposing flashes within any `1.0 s` window covering `> 25%` of visual field where either:
  - General flash: linearized luminance delta `ΔL >= 0.10` with darker state `< 0.80`; OR
  - **Normative WCAG 2.2 Saturated Red Flash:** `R / (R + G + B) >= 0.8` AND `(R - G - B) * 320 > 20` (where `R, G, B` are linearized `[0, 1]`). *Never use `YDIF` or undefined CIE `(u', v')` on black pixels.*
- **Audio Description (AD):** Describe only in natural dialogue pauses, present tense, duck stereo program `6–12 dB` (`2–15 ms` attack). Note that Python raw-RGB flash checks are **triage only** — certified broadcast PSE requires Harding FPA / BATON (log under `GAP`).
