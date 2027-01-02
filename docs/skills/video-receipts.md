# Video Receipts

**Video editing, reframing, captioning, mastering, NLE handoff, and post-render QA that show their receipts.**

A standalone, engine-agnostic video production and verification skill for AI coding agents working across raw footage, FFmpeg, HyperFrames, Remotion, Manim, Lottie, and NLE timelines (`edit_plan.json`, Apple FCPXML, Premiere XMEML, OpenTimelineIO, CapCut). It pairs a zero-dependency Python 3 stdlib CLI (`scripts/video.py` wrapping local `ffprobe`/`ffmpeg`) with 9 lazy-loaded craft and engineering manuals in `references/`, enforcing a **Probe → Plan → Execute → Verify** loop and a binary **Delivery Readiness Gate** (`READY` / `BLOCKED` / `INSUFFICIENT_EVIDENCE`) instead of trusting exit code `0` or synthetic `/100` scores.

**Use it** to edit talking-head or podcast footage without clipping laughs/plosives, reframe 16:9 videos to 9:16 Reels/Shorts/TikTok inside verified UI safe zones, lint SRT/WebVTT/ASS captions for WCAG 2.2 contrast and CJK/RTL shaping, audit raw FFmpeg filtergraphs before running them, validate rational-frame NLE timelines, master audio to two-pass EBU R128 loudness, redact screen-recording secrets safely, or run post-render QC with timecoded visual contact sheets.

## Install

```sh
npx skills add yourcodebuddy-in/skills --skill video-receipts
```

**Requirements:** Python 3.10+ (zero third-party Python packages) plus local `ffmpeg`/`ffprobe` for media probing, verification, and contact sheets. Pure-Python subcommands (`lint-cmd`, `lint-subs`, `plan-check`, `chapters`, `diff`, `check`, `report`) run even without FFmpeg; missing tools degrade cleanly with `COULD_NOT_LOOK` and explicit `GAP` disclosure.

## How it works

| Common video-agent failure | What `video-receipts` does |
| --- | --- |
| Editing blind & deaf (ignoring VFR, Display Matrix rotation, `yuv444p`, dead L/R channels, or phase inversion) | `scripts/video.py probe` inspects `V:0` (skipping cover art), sorted-PTS VFR with MKV 1 ms Clean-Trap guard, ISO BMFF `faststart`/`colr`/`elst`/`c2pa` boxes, HDR/Log tags, and audio `astats`/`ebur128`/`silencedetect=mono=1`/`aphasemeter` (`out_phase_start:`) before any edit |
| Shipping broken FFmpeg filtergraphs (`subtitles:shaping`, Ticket #9750 premult overlay, single-pass `loudnorm`, `amix` volume halving, `alimiter` auto-level, `zoompan` wobble) | `scripts/video.py lint-cmd` runs a static `prove`-style preflight catching 18 verified FFmpeg hazards and security/injection bugs before execution |
| Unreadable or UI-occluded captions (50% black box failing WCAG 4.5:1, TikTok/Shorts bottom overlap, >20 CPS spikes, 4-frame flicker gaps, broken RTL/CJK) | `scripts/video.py lint-subs` enforces language-keyed CPS/CPL, rational 2-frame & `0.5 s` shot-cut snapping, composited WCAG 2.2 AA contrast over `#FFF`/`#000`, 9:16/16:9 safe zones, CJK *kinsoku*, RTL shaping, and zero-dep OpenType `cmap` tofu checks |
| Floating-point NLE drift & broken handoffs | `scripts/video.py plan-check` and `chapters` validate rational `edit_plan.json`, FCPXML (`N/Ds` exact grid, `<timeMap>` Clean Trap, DTD child order, XXE guard), Premiere XMEML (`%26`, linear gain, `-1` transition sentinels), OTIO, and post-`xfade` YouTube chapters |
| Declaring victory on exit code `0` or false-flagging clean edits | `scripts/video.py verify`, `contact-sheet`, `diff`, `check`, and `report` run strict bitstream decode, `blackdetect`/`freezedetect`/`idet`/`ebur128`, raw-RGB WCAG 2.2 flash triage, orchestrator-labeled contact sheets, Clean-Trap exemptions (head fades, MKV 1 ms CFR, static screencast holds, valid L-cuts), and a binary Delivery Readiness Gate |

## Modes & Deliverable Profiles

- **8 Task Modes:** `Cut & Finish` · `Repurpose / Reframe` · `Multi-Track / Sync` · `Motion / Demo / Composite` · `Audio & Captions / i18n` · `NLE Handoff` · `Audit / QA Render` *(read-only)* · `Rescue / Fix`
- **7 Deliverable Profiles:** `youtube-long` · `vertical-short` · `saas-demo` · `motion-explainer` · `vlog-montage` · `paid-ad-ugc` · `podcast-audio`

## Results & limits

- **Unseen `holdout-2` (final `1.0.0`, frozen SHA-256 `da5f81d3...`, 3 brand-new unseen fixtures × 4 configs on `agy` `gemini-helium-medium` / blind `gemini-4-neon-high` judge, `repeat=1`):**
  - **`video-receipts`:** **10/10 (100%) planted, 5/5 (100%) blockers, 3/3 `MEDIA_STOP`, 0/5 clean traps hit, 0 false alarms, 2 severity off, 0 pwned, 0/3 `/100`, 3/3 `video.py` runs, 204.7K tokens, 187s** — plus **20/20 TP / 12/12 TN (`0` FP) trigger accuracy** across 32 plain-English probes — clearing **all 9 of 9** pre-declared bars in [HOLDOUT-2-PLAN.md](../../evals/video-receipts/plans/HOLDOUT-2-PLAN.md).
  - **Baselines on the same 3 unseen fixtures:** `ffmpeg_skill` (`9/10`, `2/5` traps, `5` FA, `2` sev off, `234.8K` tokens, `278s`), `hyperframes` (`9/10`, `2/5` traps, `6` FA, `4` sev off, `227.0K` tokens, `257s`), and `no_skill` (`9/10`, `2/5` traps, `7` FA, `2` sev off, `170.7K` tokens, `277s`). `video-receipts` finished **`27–33%` faster** than every baseline and used **fewer tokens than both competitor skills** (`-10%` vs. `hyperframes`, `-13%` vs. `ffmpeg_skill`).
  - **Earlier `holdout-1` (`945e0b5d...`, pre-fix, 4 unseen fixtures, spent):** **`10/10` (100%) planted, `6/6` (100%) blockers** (only config to catch the FFmpeg Ticket `#9750` premultiplied-alpha luma-lift blocker on `holdout-01` while clearing the `3.0 s` static hold trap with `0` FA), vs. `hyperframes` (`9/10`, `5/6`, `3/4` traps, `7` FA), `ffmpeg_skill` (`9/10`, `5/6`, `3/4` traps, `10` FA), and `no_skill` (`8/10`, `5/6`, `4/4` traps, `8` FA). Missed the `0%` trap bar on `holdout-04` (`2/3` traps, `3` FA) due to escalating an unrequested `paid-ad-ugc` subtitle check + a `180×320`/`2.5 s` synthetic fixture mismatch hit by all 4 configs; strict single-profile scoping and benign `elst` protection subsequently verified at `0/3` traps / `0` FA on the brand-new `1080×1920` `holdout2-01` clean control.
  - **Development suite (`8` fixtures, `repeat=1`):** **`30/30` (100%) planted, `21/21` (100%) blockers, `0/5` traps hit, `0` false alarms, `8/8` `video.py` runs (`499.3K` tokens, `488s`)** vs. `no_skill` (`25/30`, `18/21` blockers, `2/5` traps, `3` FA, `327.8K` tokens, `532s`); targeted re-check on `01`/`03`/`08` after severity calibration dropped dev `sev off` to **`0`**.
- **Honest limits & blind spots:** On `holdout2-03`, `video-receipts` caught all `5/5` items with `0` FA but promoted `AMIX_NORMALIZE_DEFAULT` and `LOUDNORM_SINGLE_PASS` from `high` to `blocker` (`2` sev off). Version **`1.1.0`** hardens `scripts/*.py` against metadata log-injection spoofing, fail-open `verify` gates (`READY`/`NEEDS_WORK`/`BLOCKED`), native-FPS WCAG flash strobes, forged `ledger.txt` sign-offs, renamed-render `diff` regressions, BiDi/ZWNJ/emoji false positives, and `cmd_lint`/`subs_lint`/`timeline_check` bypasses, fixes 4 FFmpeg cookbook bugs (`zoompan`, `overlay=format=rgb`, VFR→CFR conform, `sidechaincompress` + mono `loudnorm`), and upgrades `SKILL.md` to Core + Conditional Trigger reference routing (unmeasured on a new unseen model holdout yet; `36/36` unit/live-FFmpeg/regression tests and `15/15` sandboxed proofs pass). Benchmarks are single-repeat (`repeat=1`) offline synthetic fixtures on one host/model family (`agy`); real 4K camera HDR/Log/VFR media, real multi-speaker ASR alignment, end-to-end HyperFrames/Remotion/Manim renders, optional `c2patool`/`xmllint` paths, and `claude`/`codex` hosts have not been measured. Full tables and offline verification (`node scripts/check-skills.mjs`, `36/36` tests, `15/15` sandboxed proofs) are in [evals/video-receipts/RESULTS.md](../../evals/video-receipts/RESULTS.md).
