# Editorial Craft, Pacing, Retention Grammar & Format Playbooks

Use this manual for **Cut & Finish**, **Motion / Demo / Composite**, and creative structure reviews. All numeric pacing figures below are **directional craft priors**, not mechanical hard-fail gates — always respect explicit user taste and the 7 Clean Traps in §4.

---

## 1. Foundational Editing Principles Translated to Agent Rules

- **Walter Murch's Rule of Six (ordinal sacrifice hierarchy, bottom-up):**
  1. **Emotion / Trust** (highest — never sacrifice authentic delivery for neat continuity)
  2. **Story / Argument Progression** (every cut advances a claim, proof, or beat)
  3. **Rhythm** (prosody, blinks, musical phrases)
  4. **Eye-Trace** (critical on mobile & fast cuts `<2.0 s`: align outgoing & incoming focal points near the same X/Y region; override Rule of Thirds for center crosshair alignment when ASL `<2.0 s`)
  5. **2D Planarity** (180° screen-direction axis)
  6. **3D Spatial Continuity** (sacrifice first when higher layers demand it)
- **Single-Camera Punch-In Zoom Rules (1080p export timeline):**
  - `101–109%`: **Forbidden Glitch Zone** (reads as accidental crop/stabilization jump).
  - `110–125%`: **Jump-Cut Masking Sweet Spot** (`112%` subtle default; `115–120%` B-cam proxy).
  - `126–130%`: **1080p Talking-Head Hard Ceiling** (softens visibly past 130%).
  - `131–200%`: **4K source in 1080p timeline only** (keep native 4K resolution until final scale).
  - **Eye-Height Lock:** Shift Y-offset on every punch-in so the speaker's eyes stay at identical vertical pixel height (`Y ≈ 25–35%` on 9:16, `33–40%` on 16:9). Never metronome `100%/120%` more than 2 consecutive sentences.
- **Match-Action Cutting:**
  - Wide → Close-Up (contraction): `2–3 frames` (`83–125 ms @ 24p`) **action overlap**.
  - Close-Up → Wide (enlargement): `2–4 frames` (`83–167 ms`) **temporal ellipsis**.

---

## 2. Seven-Profile Comparative Pacing Matrix

| Format Profile | Opening Hook (`0–5 s`) | Target ASL / Cadence | B-Roll | Silence Trim | Captions | Music & SFX | Ending / CTA |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **`youtube-long`** *(essays, deep dives)* | `0–5 s` literal proof of title/thumbnail; zero logo bumper | `3.5–6.0 s` varied ASL; visual reset every `12–30 s`; chapters `2–4 min` (`≥3`, `≥10 s`, starts `00:00`) | `20–40%` claim-driven | Trim `>0.4–0.6 s`; keep `100–200 ms` breaths & `0.8–1.5 s` reflective beats | Sidecar CC only (no constant burned-in) | `-14 LUFS`, duck `15–20 dB`, shift/drop at chapters | Zero `"Thanks for watching"`; `5–10 s` value bridge into End Screen (keep lower/upper-right 16:9 card slots clear in final `5–20 s`) |
| **`vertical-short`** *(Reels/Shorts/TikTok)* | Frame 1–2 motion + 4–6w upper-mid hook text; `0–2 s` full hook clause | `1.5–2.5 s` ASL (reset `2–4 s`); ban `<1.0 s` strobe; sweet spot `15–34 s` | `20–40%` (`1.5–2.5 s` inserts *after* 3 s hook; `1.0 s` min quick proof) | Trim `>0.30 s` to **`130–200 ms`** (`50–70 ms` pre + `80–100 ms` post); keep `50–80 ms` frame-0 pre-roll | Mandatory burned-in (`18–22 CPL` @ `≥67 px`, `social_organic` box; TikTok organic `y≤1260`) | `-14 LUFS`, duck `15–20 dB` below VO | Abrupt payoff or seamless circular loop; zero outro card |
| **`saas-demo`** *(demos & tutorials)* | Demo: `0–5 s` problem/outcome, frame 1 = crisp UI. Tutorial: `0–10 s` end-state | Demo: `45–120 s`, `≥3.1 s`/zoom beat. Tutorial: `≤6 min` chunks, switch cam/UI every `20–40 s` | Real/rebuilt UI; **0%** generic office stock | Cut frozen idle `>0.5 s`; keep `0.5–1.2 s` step-boundary holds | Demo: `<8w` callouts `≥2.0 s` + CC. Tutorial: CC + UI callouts, **no** verbatim burned-in | Demo: light pulse + UI clicks `-24 LUFS`. Tutorial: **ZERO music bed** | Demo: `5–10 s` outcome + static logo/URL `2.0–4.4 s` |
| **`motion-explainer`** *(launch & brand)* | Explainer: hook readable in `0.2 s`. Brand: `0–5 s` human truth, zero slow logo | Explainer: `~150 wpm`, phrase `≥1.2 s`. Brand: `2–3 s` base + `4–8 s` emotional holds | Bespoke motion / live-action | `0.3–0.6 s` clause gaps; keep `1.0–3.0 s` brand silences | Max `~6 words`/card; clear outgoing before incoming | Lock music **before cutting**; musical button ending | Static end card `2.0–4.4 s` *after* motion settles |
| **`vlog-montage`** *(travel & beat edits)* | Montage: `0–4 s` calm wide hero (`1–2 bars`). Vlog: `0.5–1.5 s` J-cut teaser | 4-part energy arc (`2–4 s` open → `2 s` build → `1 s` pre-drop → `0.5 s` peak + `2–3 s` hero holds → `4 s` release) | Montage `90–100%`; Vlog `5–10 s` cutaways | Vlog `>0.5–0.7 s`; keep `0.5–1.5 s` pre-drop breath | Minimal location/date cards (`2–3 s`) or CC | Music chosen first; nat-sound `-18..-24 dB` below VO (`~-32..-38 LUFS` ST) | Hold final hero `4–6 beats` (`2.5–4.0 s`) on last bar |
| **`paid-ad-ugc`** *(performance ads)* | TikTok/Reels UGC: lead `0–3 s` with human/problem (no slow logo); **YouTube 5 s skippable / 6 s bumper**: show brand/product within `0–5 s`! | `1.5–2.5 s` ASL (TikTok/Reels), `2.0–3.0 s` (Shorts/Feed); `15–30 s` total; modular 3–5 hooks | Human UGC + `1.5–2.5 s` product proof (`1.0 s` min flash) | Keep **`50–80 ms`** frame-0 pre-roll; trim `>0.30 s` to **`130–200 ms`** (never slice plosive onsets!) | Native burned-in 3–5w (`16–18 CPL` @ `≥67 px`) in **`social_ads_strict` (`660×960`)** | Subtle native bed (`-18..-24 dB` below VO); `-14 LUFS` (or `-12/-2` opt-in) | Final `2–5 s`: 1 spoken+visual CTA on product-in-use; never fade to logo |
| **`podcast-audio`** *(audio & video podcasts)* | `0–10 s` cold-open sharpest exchange or episode thesis; no 30 s music intro | Audio-only or `5–12 s` multi-cam switches (2-speaker split during rapid banter) | `0–15%` chapter cards/clips | Trim dead air `>1.2 s` only; preserve `100 ms` pre / `180 ms` post pads & natural banter | Sidecar transcript + ID3 `CHAP` / Podcasting 2.0 JSON chapters (CBR MP3/AAC, never VBR MP3) | `-16 LUFS` stereo/dual-mono, match hosts `±1 LU`, duck crosstalk `6–10 dB` (no harsh gates) | Crisp takeaway + next-episode hook; no rambling 2 min goodbye |

*For narrative films `>15 s` with an open brief:* propose **3 genuinely different storylines in plain words** before building, and lock a numeric spec (no vague adjectives like "snappy" or "modern" — convert every adjective into frame counts, easing, and palette tokens).

---

## 3. Screen + Webcam 4-State Machine & UI Auto-Zoom

Switch states roughly every `20–40 s` at conceptual pivots (never leave a permanent corner PiP obscuring UI):
1. **Full-Screen Talking Head:** Opening `5–15 s`, chapter pivots, closing; exit immediately when referencing a specific on-screen UI element.
2. **Full-Screen UI + Corner PiP:** PiP `25–35%` scale (`<=40%`), 1 consistent corner; **auto-hide/shrink** whenever UI zoom `>1.5×`, cursor enters PiP bounding box, or dense code/tables appear.
3. **Full-Screen UI Only:** Dense code, config, zooms `>1.5×`, click clusters.
4. **Vertical Split Stack (Top/Bottom):** Mandatory fallback for 9:16 software tutorials (avoids chin/menu crops).

**UI Auto-Zoom Constraints:**
- Establish unzoomed UI `>= 1.0 s` before zooming; cluster clicks within `<= 1.0 s` and `<= 200 px`.
- Scale: `1.5×–2.0×` default (`2.5×–3.0×` Retina/4K only; **ban `>= 4.0×`**).
- Timing: zoom-in `0.5–0.6 s`, zoom-out `0.7–1.0 s`, critically damped spring (`bounce = 0.0`, hard cap `<= 0.2`; `>0.4` induces nausea).
- **Minimum Readability Hold Time** (measured *after* zoom settles):
  $$T_{\text{hold}} = \max\!\left(1.8\text{ s},\;\; 0.90\text{ s} + \frac{N_{\text{chars}}}{\text{CPS}}\right) \quad (\text{CPS} = 17\text{ general},\; 15\text{ dense code})$$

---

## 4. Seven Clean-Trap Exemptions (DO NOT Auto-Fix When Active)

1. **Slow-burn documentary / film essay / brand film:** High shot-length variance (`CV > 0.8`) or evolving internal performance — do not enforce short-form ASL ceilings.
2. **Dramatic / comedic silence (`0.6–3.0 s`):** Post-climax beat, rhetorical question, audible sigh/laugh, or natural room-tone pause — never strip to `0 ms`.
3. **Intentional `0.8–2.5 s` fade-in from black:** Outside autoplay social/paid feeds (`channel ∉ {TikTok, Reels, Shorts, paid-ad-ugc}`), monotonic luminance ramp over `>= 12` frames with synced audio fade is clean.
4. **Raw authentic UGC / personal vlog:** Handheld daylight and honest jump cuts are intentional — do not slather glossy LUTs or 3D transitions.
5. **Zero background music in technical tutorials:** `saas-demo` / coding walkthrough / lecture tutorials should default to **music OFF** (cognitive load / Coherence Principle).
6. **Uncut live single-take (live coding / drawing):** Continuous visual progression in the focal region bypasses ASL cut ceilings.
7. **Intentional off-beat tension cuts & natural room tone:** Do not blindly quantize dramatic beats to a music grid or nuke clean room tone (`SNR >= 35 dB`).

---

## 5. 10-Point Anti-Slop Gate

Reject or revise edits that exhibit:
1. Metronomic `<1.0 s` strobe hyper-cutting (exempting brief `0.5 s` beat-synced montage drop peaks) or `>= 4` identical-length consecutive shots.
2. Literal keyword-wallpaper stock B-roll or uncanny AI-generated hands/SKUs.
3. Glitch punch-ins (`101–109%`), over-scaled 1080p (`>130%`), `>= 4×` UI zooms, or bouncy springs (`>0.2`).
4. Sudden `> +5 LU` short-term volume jumps, un-ducked music, or unfaded click splices.
5. Generic whoosh/riser/ding spam (`>1–4 SFX/min` long-form, `>1/5 s` short-form, repeated identical SFX).
6. UI-occluded, cut-straddling, or speed-breaching captions (`>20 CPS` 16:9 EN, `>22 CPS` social/HI, `>23 CPS` AR SDH).
7. Breathless mid-word clipped consonants (`<60 ms` pad) or erased laughs.
8. Jittery per-frame face tracking, chin crops (`<15%` bottom head clearance), or liquid morph-cut warps over moving hands.
9. Transition preset diarrhea (`<90%` straight/J/L cuts, dissolves inside dialogue, `>1` stylized transition family).
10. Slow `>5 s` logo bumpers or `"Thanks for watching"` sign-off cliffs.
