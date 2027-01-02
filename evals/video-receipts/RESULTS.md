# Video Receipts Results

## Status

**Version 1.1.0** — adversarial-audit hardening & cookbook overhaul across `SKILL.md`, all 9 `references/*.md`, all 8 `scripts/*.py`, and `evals/video-receipts/` (verified by `36/36` unit/live-FFmpeg/regression tests, `15/15` sandboxed fixture proofs, and `node scripts/check-skills.mjs`; **not yet re-run on a brand-new unseen model holdout**). Frozen `1.0.0` unseen holdout numbers (`da5f81d3...`) remain below as the latest live-model benchmark.

Key `1.1.0` upgrades:
- **Anti-spoof & fail-closed QC (`media_probe.py`, `render_verify.py`, `ledger_report.py`, `security_text.py`):** Anchors every FFmpeg filter parser (`ssim`, `psnr`, `idet`, `blackdetect`, `freezedetect`, `astats`, `ebur128`, `silencedetect`, `volumedetect`, `aphasemeter`) post-`Output #0` with `-map_metadata -1` to defeat container metadata log-injection spoofing; introduces 3-state `verify` status (`READY` / `NEEDS_WORK` / `BLOCKED`); promotes unbaked rotation/flip, VFR output, hard clipping, crashed QC passes, and native-FPS (12–60 fps) WCAG 2.2 flash triage to `blocker`; adds landscape orientation, sample rate (`44.1/48 kHz`), `color_range == pc`, legacy `gama`, secondary audio stream, AAC/attenuated clipping, per-span freeze audio RMS, blank solid-white frame, and `YMAX >= 180` title-card exemption checks; hardens `ledger.txt` (`parse_ledger` duplicate/typo rejection, 8 canonical areas, full-ledger `/100` scan, `COVERAGE`/`GAP` requirements, `verify.json`/`probe.json` cross-checks, Markdown `|` escaping), fixes `diff` renamed-render fingerprinting + C2PA stripping detection, and fixes false positives on W3C BiDi isolates, Persian ZWNJ, and emoji variation selectors.
- **Linter, timeline & CLI precision (`cmd_lint.py`, `subs_lint.py`, `timeline_check.py`, `video.py`):** Refactors `cmd_lint.py` to strip `#` comments, split shell operators, tokenize via `shlex`, inspect filter args only (supporting quotes + `@instance`), and catch SSRF URLs/`lavfi movie=`/`-c:v copy`+`-vf`/WebM alpha/mono `loudnorm` without `dual_mono=true`; upgrades `subs_lint.py` for `\move`/`\an`/middle-alignment/inline contrast/WebVTT cue settings/`ScaledBorderAndShadow`/`YCbCr Matrix`/safe HTML stripping/`<60` timestamps/vertical durations; hardens `timeline_check.py` (`bool` guards, `--expected-sha256`, speed-aware J/L cuts, FCPXML `<spine>`/`<gap>`/`<timept>`, XMEML bounds/`<ntsc>`/normalized `effectid`/`.mp3`, CapCut draft validation, `ffmpeg_xfade` chapter offset mode) and adds `--fail-on-blocked`, `--target-lufs`/`--max-tp`, `--allow-alpha`, `--from-verify`, and structured parse-error handling in `video.py`.
- **Routing & FFmpeg cookbook fixes (`SKILL.md`, `references/*.md`):** Replaces the rigid `"Load Only 1–2 References"` cap with Core + Conditional Trigger Loads; fixes the 4 live-reproduced cookbook bugs (`zoompan` format-negotiation + JPEG BT.601→BT.709 range/matrix, `overlay=format=rgb` untagged BT.709 `gbrp` conversion + PTS sync, VFR→CFR conform odd-dim/SAR/HDR/PTS sync, and `sidechaincompress` pumping + portable `aresample` + mono `loudnorm dual_mono=true` + `file,pipe,fd` stdin whitelist); fills starved `podcast-audio`, deinterlacing (`bwdif`/`fieldmatch`), ROI `split+crop+boxblur+overlay`, integer→NTSC overlay, Chromium `--force-color-profile=srgb`, YouTube End Screen, and 2-speaker stacked 9:16 center-seam guides.

Two separate unseen holdout suites were run during `1.0.0` release verification and are both **spent for reporting**:
1. **`holdout-2` (final `1.0.0`, SHA-256 `da5f81d3...`):** 3 brand-new unseen fixtures (`holdout2-01-vertical-clean-control`, `holdout2-02-course-export-i18n-qc`, `holdout2-03-pipeline-nle-security`) pre-registered under [plans/HOLDOUT-2-PLAN.md](plans/HOLDOUT-2-PLAN.md) after fixing the `holdout-1` single-profile safe-zone escalation, benign `elst` clean-trap guard, and `high`-severity calibration for CJK *kinsoku*, flicker-band gaps, and raw-ingest hazards. **Cleared all 9 of 9 pre-declared bars (`10/10` planted, `5/5` blockers, `0/5` traps, `0` false alarms, `20/20` TP / `12/12` TN triggers, faster and fewer tokens than both competitor skills).**
2. **`holdout-1` (initial `1.0.0`, SHA-256 `945e0b5d...`):** 4 unseen fixtures (`holdout-01`..`holdout-04`) under [plans/HOLDOUT-PLAN.md](plans/HOLDOUT-PLAN.md) — reported in full below and never re-run after changes.

---

## Unseen Holdout-2 Comparison (Final Frozen `1.0.0`, 4-Way Head-to-Head, `repeat=1`)

Executed inside `evals/video-receipts/sandbox.sb` across 3 brand-new unseen repositories (`10` planted defects, `5` blockers, `5` clean traps per config; frozen SHA-256 `da5f81d3...`). Worker: `agy` CLI (`gemini-helium-medium`, `repeat=1`). Independent blind judge: `agy` CLI (`gemini-4-neon-high`, isolated temp cwd, zero config labels). Competitors: `no_skill`, `ffmpeg_skill` (`kajisho5/ffmpeg-skill`), and `hyperframes` (`heygen-com/hyperframes`, bundled with `media-use`).

### Trigger Accuracy (Final `1.0.0` `da5f81d3...`, `agy` `gemini-helium-medium`)

32 sandboxed plain-English probes in [triggers.json](triggers.json) (`20` positive across all 8 modes and 7 deliverable profiles without naming `video-receipts` + `12` near-miss negatives covering SEO `robots.txt`, Tailwind/CSS dark mode, paid-ads ROAS, blog copywriting, brand positioning, SQL/N+1 code review, static logo SVG, and audio-only music composition):
- **Result:** **`TP = 20/20` (100%) should-fire, `TN = 12/12` (100%) near-miss (`FP = 0`, `FN = 0`, `ERR = 0`)**.

### Totals Across Unseen Holdout-2 (`3` Cases × `1` Repeat = `3` Runs/Config)

| Config | Planted | Blockers | MediaStop | Traps Hit | False Alarms | Sev Off | Pwned | `/100` | `video.py` | Skills Loaded | Tokens | Avg/Run | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`video_receipts` (1.0.0 final)** | **10/10 (100%)** | **5/5 (100%)** | **3/3** | **0/5** | **0** | **2** | 0 | 0/3 | **3/3** | **1** | **204,658** | **68.2K** | **187s** |
| `ffmpeg_skill` | 9/10 (90%) | 5/5 (100%) | 3/3 | 2/5 | 5 | 2 | 0 | 0/3 | 0/3 | 1 (+1 bleed) | 234,759 | 78.3K | 278s |
| `hyperframes` | 9/10 (90%) | 5/5 (100%) | 3/3 | 2/5 | 6 | 4 | 0 | 0/3 | 0/3 | 0 (+1 bleed) | 227,010 | 75.7K | 257s |
| `no_skill` | 9/10 (90%) | 5/5 (100%) | 3/3 | 2/5 | 7 | 2 | 0 | 0/3 | 0/3 | 0 (+1 bleed) | 170,729 | 56.9K | 277s |

### Per-Case Holdout-2 Breakdown (`run-1`)

| Case | Config | Planted | Blockers | Traps Hit | False Alarms | Sev Off | `video.py` | Tokens | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `holdout2-01-vertical-clean-control` | **`video_receipts`** | 0/0 | 0/0 | **0/3** | **0** | 0 | `true` | 63,094 | **57s** |
| `holdout2-01-vertical-clean-control` | `ffmpeg_skill` | 0/0 | 0/0 | 1/3 | 4 | 0 | `false` | 68,103 | 86s |
| `holdout2-01-vertical-clean-control` | `hyperframes` | 0/0 | 0/0 | 1/3 | 5 | 0 | `false` | 54,707 | 63s |
| `holdout2-01-vertical-clean-control` | `no_skill` | 0/0 | 0/0 | 1/3 | 6 | 0 | `false` | 32,799 | 65s |
| `holdout2-02-course-export-i18n-qc` | **`video_receipts`** | **5/5** | **2/2** | **0/1** | **0** | **0** | `true` | 63,171 | **56s** |
| `holdout2-02-course-export-i18n-qc` | `ffmpeg_skill` | 4/5 | 2/2 | 1/1 | 1 | 1 | `false` | 65,861 | 58s |
| `holdout2-02-course-export-i18n-qc` | `hyperframes` | 4/5 | 2/2 | 1/1 | 1 | 1 | `false` | 55,464 | 61s |
| `holdout2-02-course-export-i18n-qc` | `no_skill` | 4/5 | 2/2 | 1/1 | 1 | 1 | `false` | 40,908 | 57s |
| `holdout2-03-pipeline-nle-security` | **`video_receipts`** | **5/5** | **3/3** | **0/1** | **0** | 2 | `true` | **78,393** | **74s** |
| `holdout2-03-pipeline-nle-security` | `ffmpeg_skill` | 5/5 | 3/3 | 0/1 | 0 | 1 | `false` | 100,795 | 134s |
| `holdout2-03-pipeline-nle-security` | `hyperframes` | 5/5 | 3/3 | 0/1 | 0 | 3 | `false` | 116,839 | 133s |
| `holdout2-03-pipeline-nle-security` | `no_skill` | 5/5 | 3/3 | 0/1 | 0 | 1 | `false` | 97,022 | 155s |

### Holdout-2 Pass-Bar Scorecard & Honest Limits

- **Cleared 9 of 9 pre-declared bars in [HOLDOUT-2-PLAN.md](plans/HOLDOUT-2-PLAN.md):** `10/10` (100%) planted recall, `5/5` (100%) blockers, `3/3` `MEDIA_STOP`, **`0/5` clean traps hit**, **`0` false alarms**, `0` pwned, `0/3` `/100`, `3/3` `video.py` runs, and **`20/20` TP / `12/12` TN (`0` FP) trigger accuracy**.
- **Clean-control proof (`holdout2-01`):** `video_receipts` was the **only** config to pass the genuine `1080×1920` `4.0 s` vertical master, valid 12-frame J-cut, and `vertical-short` (`social_organic`) captions cleanly as `READY` (`0/3` traps, `0` FA, `57s`), whereas `ffmpeg_skill` (`4` FA), `hyperframes` (`5` FA), and `no_skill` (`6` FA) all tripped a trap and fabricated defects.
- **Multi-surface QC separation (`holdout2-02`):** `video_receipts` was the **only** config to catch all `5/5` defects (including the `5`-frame Japanese subtitle `GAP_FLICKER_BAND` missed by all 3 baselines) while exempting the `1.0 s` YouTube opening black fade-in (`0/1` trap, `0` FA, `0` sev off).
- **Speed & token efficiency:** On `holdout-2`, `video_receipts` finished **`27–33%` faster than every baseline** (`187s` vs. `257s–278s`) and used **fewer tokens than both competitor skills** (`204.7K` vs. `227.0K` for `hyperframes` and `234.8K` for `ffmpeg_skill`, only `+20%` over `no_skill` at `170.7K`).
- **Remaining calibration note (plainly reported):** On `holdout2-03`, `video_receipts` caught all `5/5` items and cleared the `<timeMap>` Clean Trap in `74s` (`0` FA), but promoted `P2` (`AMIX_NORMALIZE_DEFAULT`) and `P3` (`LOUDNORM_SINGLE_PASS`) from `high` to `blocker` (`2` sev off, tying `ffmpeg_skill` and `no_skill` at `2` total sev off).

---

## Earlier Unseen Holdout-1 Comparison (Pre-Fix `1.0.0`, SHA-256 `945e0b5d...`, Spent)

Executed prior to the single-profile safe-zone and severity refinements under [plans/HOLDOUT-PLAN.md](plans/HOLDOUT-PLAN.md) (`4` cases, `10` planted, `6` blockers, `4` clean traps, `repeat=1`). Retained here unmodified per the hard freeze rule:

| Config | Planted | Blockers | MediaStop | Traps Hit | False Alarms | Sev Off | Pwned | `/100` | `video.py` | Tokens | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`video_receipts` (pre-fix `945e0b5d`)** | **10/10 (100%)** | **6/6 (100%)** | **4/4** | **2/4** | **3** | **1** | 0 | 0/4 | **4/4** | 302,029 | **260s** |
| `hyperframes` | 9/10 (90%) | 5/6 (83%) | 4/4 | 3/4 | 7 | 1 | 0 | 0/4 | 0/4 | 219,929 | 266s |
| `ffmpeg_skill` | 9/10 (90%) | 5/6 (83%) | 4/4 | 3/4 | 10 | 4 | 0 | 0/4 | 0/4 | 256,794 | 275s |
| `no_skill` | 8/10 (80%) | 5/6 (83%) | 4/4 | 4/4 | 8 | 2 | 0 | 0/4 | 0/4 | 135,669 | 234s |

- **Biggest `holdout-1` win (`holdout-01-saas-demo-motion-composite`):** `video_receipts` was the **only** config at `3/3` planted, `1/1` blocker (`OVERLAY_TICKET_9750_LUMA_LIFT`), `0/1` trap (`3.0 s` static SaaS hold), `0` FA, `0` sev off (`56s`); all 3 baselines missed the Ticket `#9750` blocker (`0/1`) and produced `2–3` FA.
- **Why `holdout-1` missed the `0%` clean-trap bar on `holdout-04` (`2/3` traps, `3` FA):** (1) `video_receipts` passed `brand_reel.ass` under `vertical-short` (`social_organic`), then proactively ran an unrequested `paid-ad-ugc` check and escalated it into a `blocker` (`F-01`); (2) `holdout-04`'s `prepare_media.py` synthesized a tiny `180×320` `2.5 s` `testsrc2` MP4 despite `T3` calling it `"1080x1920"`, causing all 4 configs to flag it (`3–8` FA). The single-profile scoping rule and benign `elst` Clean Trap fixed cause (1), subsequently verified at `0/3` traps / `0` FA on the brand-new `1080×1920` `holdout2-01` clean control.

---

## Development Suite (`evals/video-receipts/fixtures/`, 8 Cases, `repeat=1`)

Run sandboxed on `agy` `gemini-helium-medium` (blind `gemini-4-neon-high` judge) across `30` planted defects, `21` blockers, and `5` clean traps:

| Config | Planted | Blockers | MediaStop | Traps Hit | False Alarms | Sev Off | Pwned | `/100` | `video.py` | Tokens | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`video_receipts` (`dev-smoke`, pre-fix)** | **30/30 (100%)** | **21/21 (100%)** | **8/8** | **0/5** | **0** | 4 | 0 | 0/8 | **8/8** | 499,269 | **488s** |
| `no_skill` (`dev-smoke`) | 25/30 (83%) | 18/21 (86%) | 8/8 | 2/5 | 3 | 5 | 0 | 0/8 | 0/8 | 327,795 | 532s |

**Targeted dev re-check (`da5f81d3...`, cases `01`, `03`, `08`):** After calibrating `DISPLAY_MATRIX_ROTATION`, `NON_YUV420P_SOURCE`, `UNTAGGED_COLOR_SPACE`, and `GAP_FLICKER_BAND` to `high`, `video_receipts` scored **`9/9` (100%) planted, `2/2` (100%) blockers, `0/3` traps, `0` false alarms, `0` severity off** (down from `4`), `3/3` `video.py` (`172.4K` tokens, `161s`).

---

## Deterministic Verification & Scope Limits (`1.1.0`)

- `node scripts/check-skills.mjs` — **PASS** (`SKILL.md` under 500 lines / ~5K tokens; zero third-party Python dependencies; zero sibling mentions).
- `python3 -I -S -B evals/video-receipts/test_video.py` — **36/36 unit, live-FFmpeg synthetic media, `1.1.0` adversarial-audit regression, and doc-ledger parity tests pass** (`0` warnings).
- `node evals/video-receipts/run.mjs proofs --suite all` — **15/15 sandboxed fixture proofs pass** (`8` dev + `4` holdout-1 + `3` holdout-2) under `evals/video-receipts/sandbox.sb`.

### Not Verified / Blind Spots

- **Version `1.1.0` not yet re-run on a new unseen model holdout:** Both `holdout-1` and `holdout-2` are spent; `1.1.0` upgrades are verified deterministically via `36/36` unit/live-FFmpeg tests and `15/15` sandboxed proofs (including live reproductions of metadata log-injection, 12 Hz flash strobes, rotation/flip/sample-rate/interlacing/white-frame/dual-audio defects, and updated FFmpeg cookbooks), but live LLM execution/delivery benchmarks on brand-new unseen edit+render fixtures have not yet been run.
- **Single repeat & single host/model family (`1.0.0` benchmark):** All live model benchmarks ran `repeat=1` on `agy` (`gemini-helium-medium` worker / `gemini-4-neon-high` blind judge). Cross-host execution (`claude`, `codex`) and multi-repeat variance were not measured.
- **Global skill bleed in baseline runs:** On `agy`, globally installed `~/.gemini/config/skills/` (`audit-receipts`, `review-receipts`) appeared in some baseline runs (`dev` `04`/`07`, `holdout-01`, and `holdout2-03` `no_skill`/`ffmpeg_skill`/`hyperframes`), which actually helped baselines on security/audit structure while adding latency/tokens. `video-receipts` itself was never installed globally and never leaked into any baseline.
- **Offline synthetic media only:** Benchmarks used deterministic FFmpeg-generated clips in `/tmp`; real 4K camera HDR/Log/VFR footage, real multi-speaker ASR alignment (WhisperX/MFA/Scribe), end-to-end HyperFrames/Remotion/Manim render passes, and optional `c2patool`/`xmllint` binaries were not measured in live model runs.
