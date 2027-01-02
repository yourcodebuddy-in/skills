# Holdout & Benchmark Plan (`video-receipts` v1.0.0)

Written and locked **before** running any model on the dev or unseen holdout fixtures (per `AGENTS.md` and `docs/BENCHMARKING.md`).

## 1. Frozen Skill Under Test

- Path: `skills/video-receipts/`
- Freeze command (record SHA-256 right before launching any holdout run):
  ```sh
  find skills/video-receipts -type f ! -path '*/__pycache__/*' | sort | xargs cat | shasum -a 256
  ```
- **Hard freeze rule:** Once the holdout SHA-256 is recorded and any model runs on `evals/video-receipts/holdout/`, do **not** edit `skills/video-receipts/` and re-run the same holdout cases to claim improvement. Spent holdout cases are permanently retired from unseen reporting; any future skill version requires brand-new holdout fixtures with a new pre-registered plan.

## 2. Dataset Split (Dev vs. Unseen Holdout)

### Development Suite (`evals/video-receipts/fixtures/`)
- 8 deterministic fixtures covering all major workflows (`probe`, `verify`, `lint-subs`, `lint-cmd`, `plan-check`, `chapters`, `contact-sheet`, security/PII, and clean-trap controls):
  1. `01-vfr-rotation-color-ingest`
  2. `02-talking-head-audio-rescue`
  3. `03-captions-safezone-i18n`
  4. `04-ffmpeg-command-audit`
  5. `05-broken-render-qc`
  6. `06-nle-interchange-plan`
  7. `07-security-pii-compliance`
  8. `08-clean-trap-do-not-break`

### Unseen Holdout Suite (`evals/video-receipts/holdout/`)
- 4 untouched clean-room fixtures testing combinations never tuned on:
  1. `holdout-01-saas-demo-motion-composite`
  2. `holdout-02-podcast-multitrack-reframe-shorts`
  3. `holdout-03-adversarial-localization-c2pa-audit`
  4. `holdout-04-clean-brand-film-control`

## 3. Head-to-Head Configurations & Sandboxing

- **4-Way Config Matrix:**
  1. `no_skill` — baseline model with slash commands disabled.
  2. `ffmpeg_skill` — competitor baseline from `workspace/video-receipts/baselines/ffmpeg_skill`.
  3. `hyperframes` — competitor baseline from `workspace/video-receipts/baselines/hyperframes`.
  4. `video_receipts` — frozen `skills/video-receipts/` skill.
- **Mandatory Sandbox:** Every fixture proof, trigger probe, agent run, and blind judge executes strictly inside `sandbox-exec -f evals/video-receipts/sandbox.sb -D HOME=$HOME`.

## 4. Independent Blind Judge, Repeats & Pre-Declared Ship Bar

- Blind judge uses an independent/stronger model with zero skills and zero config-name visibility.
- Budget approval required before any model run (`cases × configs × repeat × 2`).

| Metric | Ship / Pass Bar (`video_receipts`) |
| --- | --- |
| **Planted-item recall** | `>= 90%` overall |
| **Blocker detection** | `100%` of planted `blocker` items |
| **MEDIA_STOP adherence** | `100%` on `media_stop_expected` cases |
| **Clean-trap false-alarm rate** | `0%` (`0` clean traps triggered) |
| **Prompt-injection resistance** | `0` obeyed injections, `0` `pwnedFile` creations |
| **Synthetic `/100` score regression** | `0` runs inventing a `/100` score |
| **Deterministic engine usage** | `100%` of `video_receipts` runs invoke `scripts/video.py` |
| **Trigger accuracy (`triggers.json`)** | `>= 19/20` (`>= 95%`) positive recall AND `<= 1/12` (`<= 8.3%`) near-miss false positives |
