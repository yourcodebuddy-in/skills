# Agent Skills

Skills that make AI coding agents check their own work. Each finding is tested against the code before it's reported, and each skill is measured before release, with weak results published as plainly as strong ones.

Each skill is a plain [Agent Skills](https://agentskills.io) folder, so any agent that supports the format can load it.

## Skills

| Skill | Use it to | What to expect | Details |
| --- | --- | --- | --- |
| [review-receipts](skills/review-receipts/SKILL.md) | Review a change, branch or pull request | On 35 unseen `fresh3` real PRs across 12 languages (**2.1.1**, frozen SHA-256 `8aa30581...`, `agy` `gemini-4-neon-medium` worker, blind `gemini-4-neon-high` judge, `100%` unmatched code-validated, `repeat=1`), passed all 3 pre-registered bars: **`97.5%` real issues (`79/81`)**, **`0.0%` false alarms (`0/81`)**, **`0` fabricated**, **`0` nits**, **`1` inflated severity**, and **`F1 40.0`** at **`80.8K` tokens/PR** — virtually identical tokens to clean-room `no_skill` (`78.6K`, `F1 30.6`, `69.0%` real issues, `44` nits, `5` FA, `7` inflated sev) while cutting nit/FA/OOS noise by `98%`, and cleaner than `v2.0.1` (`F1 41.1`, `94.3%` real issues, `1` FA, `3` nits, `5` inflated sev, `76.2K` tok). Tradeoffs: `2.8×` slower wall time (`370s` vs `134s`), lower key recall (`29/64` vs `36/64` plain and `31/64` on `2.0.1`), 1 timeout on 35 PRs, and same-family Neon judge (`repeat=1`) | [How it works and how it did](docs/skills/review-receipts.md) |
| [audit-receipts](skills/audit-receipts/SKILL.md) | Audit a whole codebase, or recheck an earlier audit | On 2 brand-new unseen fixtures (`parcel-dispatch-service` + `grant-review-monorepo`, **0.3.1**, frozen SHA-256 `c716133b...`, `agy` `gemini-4-neon-medium` worker, blind `gemini-4-neon-high` judge, `repeat=1`), hit **`28/28` (`100%`) planted**, **`7/7` bar**, **`22` extra valid bugs**, **`3/3` tests & layering**, **`1/1` repeated-mistake lesson & rule (`87%` sound)**, **`0` nits**, **`0/10` traps**, **`100%` files opened**, **`0` unchecked claims**, and **`2%` severity off (`1` inflated)** — beating clean-room `no_skill` (`26/28`, `0/1` lesson, `2` FA, `3` nits, `19%` sev off) and improving calibration/lessons over `v0.2.1` (`28/28`, `17` extra valid, `0/1` lesson, `0` FA, `7%` sev off). Tradeoffs: `1` FA vs `0` on `0.2.1` (partial miss on Bar 2; misstated a real SQLite crash's consequence) and **`5.8×` tokens / `4.7×` time** vs `no_skill` (`649.0K` / `14.5m` vs `112.7K` / `3.1m`), making Standard mode heavy on `<3K`-LOC repos (`Quick`/`Gate` modes exist for lighter runs); same-family Neon judge (`repeat=1`) | [How it works and how it did](docs/skills/audit-receipts.md) |
| [seo-receipts](skills/seo-receipts/SKILL.md) | Audit and fix technical SEO, codebase/pre-launch hygiene, traffic drops, and AI search visibility (GEO/AEO) | On 2 unseen holdout fixtures including a 150-page build (1.0.0, frozen skill, `gemini-helium-medium` / blind `gemini-4-neon-high` judge, 1 run each), found 13/13 planted bugs with **0/7 traps, 0 false alarms, 2/13 severity off (0/7 on the 150-page site), and 196.0K tokens** (vs. `no_skill` 2 false alarms / 6 sev off, `marketingskills` 1 trap / 2 false alarms / 5 sev off / 218.3K tokens, `claude-seo` 1 false alarm / 4 sev off / 243.8K tokens), running its zero-dep `seo.py` in 2/2 runs. Uses more tokens than `no_skill` (111.3K); live-URL and multi-repeat real-repo runs not yet measured | [How it works and how it did](docs/skills/seo-receipts.md) |
| [writing-receipts](skills/writing-receipts/SKILL.md) | Draft, edit, humanize, audit, co-write, or repurpose any writing (SaaS/B2C copy, paid ads, video/podcast/keynote scripts, blogs/newsletters, executive memos/6-pagers/board packs/proposals/crisis/PR, docs/specs/ADRs/`AGENTS.md`, UX microcopy, social, academic/grants, fiction) | Across 5 unseen holdout fixtures (`holdout-1` v1.0.0 + `holdout-2` v1.0.1 covering Draft, Repurpose, Edit, and Review on `agy` `gemini-helium-medium` / blind `gemini-4-neon-high` judge, `repeat=1`), hit **27/27 planted/required items, 8/8 blockers, 0/18 traps hit, 0 false alarms, 5/5 clean fidelity checks, 5/5 `writing.py` runs, and 6/6 TP / 0/2 FP trigger accuracy** (`1.0.1` `holdout-2`: `16/16`, `0/11` traps, `0` false alarms, `0` sev off vs. `no_skill` `2` traps / `3` FA / `2` sev off, `humanizer` `2` traps / `2` FA / `1` sev off, `marketingskills` `1` trap / `1` FA / `2` sev off / `2/3` fidelity). Uses more tokens (`65.6K/case` vs. `35.7K–50.7K`); constrained drafting tied baselines on binary checks; single-repeat offline fixtures only | [How it works and how it did](docs/skills/writing-receipts.md) |
| [frontend-receipts](skills/frontend-receipts/SKILL.md) | Design, build, extend, audit, or fix any web UI, design system, dashboard, landing page, data visualization, or frontend PR | On 2 unseen holdout fixtures (`holdout-1`, v1.0.0 frozen SHA-256 `01caa717...`, `agy` `gemini-4-neon-high` worker & blind judge, `repeat=1`), hit **13/13 (100%) planted defects/requirements, 6/6 (100%) blockers, 0/7 traps hit, 0 false alarms, 2/2 live headless Chromium Browser `READY`, 2/2 `frontend.py` + `verify` runs, 369.4K tokens, 782s**, plus **6/6 TP / 2/2 TN (`0` FP) trigger accuracy** — beating `impeccable` (`11/13`, `4/6` blockers, `1/7` trap, `0/2` Browser `READY`, `377.8K` tokens, `812s`), `no_skill` (`11/13`, `4/6` blockers, `1/7` trap, `0/2` Browser `READY`, `376.1K` tokens, `811s`), and `frontend_design` (`10/13`, `4/6` blockers, `1/7` trap, `0/2` Browser `READY` incl. `BLOCKED` WCAG 2.2 contrast failure, `337.3K` tokens, `1,101s`). Uses `+53%` more tokens than `no_skill` on the 6-case dev set (`31/31` vs. `26/31`); single-repeat offline fixtures on one host/model only | [How it works and how it did](docs/skills/frontend-receipts.md) |
| [positioning-receipts](skills/positioning-receipts/SKILL.md) | Position, reposition, name, or audit brand/product positioning, DBAs, strategic CRO, pricing/paywalls, ASO/marketplaces, public launch/PR/enterprise surfaces, and AI-era brand visibility | On 2 unseen holdout fixtures (`holdout-1`, v1.0.0 frozen SHA-256 `0f66c03a...`, `agy` `gemini-helium-medium` worker / blind `gemini-4-neon-high` judge, `repeat=1`), was the **only config at 100%**: **8/8 planted, 3/3 blockers, 0/6 traps hit, 0 false alarms, 2/2 `positioning.py` runs, 124.2K tokens, 120s**, plus **10/10 TP / 6/6 TN (`0` FP) trigger accuracy** — beating `marketingskills` (`7/8`, `0/6` traps, `145.4K` tokens, `129s`), `brand_toolkit` (`7/8`, `1/6` trap, `2` FA, `104.8K` tokens, `121s`), and `no_skill` (`7/8`, `1/6` trap, `2` FA, `39.9K` tokens, `102s`). Also hit **23/23 (100%), 0/15 traps, 0 FA** across the 6-case dev set (`320s` vs. `437s` for `no_skill` at `21/23`). Uses `3.1×` more tokens than `no_skill` on holdout (`15%` fewer than `marketingskills`) and tied baselines on `holdout-02-creator-clean-trap`; single-repeat offline fixtures on one host/model only | [How it works and how it did](docs/skills/positioning-receipts.md) |
| [ads-receipts](skills/ads-receipts/SKILL.md) | Audit, plan, troubleshoot, and verify paid acquisition across Google, Meta, TikTok, LinkedIn, Amazon, Microsoft, Apple, Reddit, CTV, and AI ads | On 4 unseen holdout fixtures (`holdout-1`, v1.0.0 frozen SHA-256 `6846a910...`, `agy` `gemini-helium-medium` worker / blind `gemini-4-neon-high` judge, `repeat=2` = `8` runs/config), hit **24/24 (100%) planted, 18/18 (100%) blockers, 8/8 Signal-STOP, 0/20 traps hit, 3 false alarms, 4 sev off, 8/8 `ads.py` runs, 700.7K tokens, 719s**, plus **20/20 TP / 12/12 TN (`0` FP) trigger accuracy** — beating `claude-ads` (`24/24`, `1/20` trap, `4` FA, `7` sev off, `634.7K` tokens), `marketingskills` (`23/24`, `17/18` blockers, `1/20` trap, `6` FA, `5` sev off, `679.9K` tokens), and `no_skill` (`24/24`, `0/20` traps, `4` FA, `4` sev off, `250.9K` tokens), and was the only config with `0` traps / `0` FA on `holdout-01`. Also hit **33/33 (100%), 21/21 blockers, 0/25 traps, 1 FA** on the 10-case dev suite vs. `no_skill` (`32/33`, `1/25` trap, `4` FA). Missed its `<=1` non-trap FA bar on `holdout-02` (`csv_audit.py` misclassified a Microsoft Search `Network` CSV as Meta in both runs) and uses `2.8×` more tokens than `no_skill`. Version `1.0.1` fixes that role classification bug and hardens `lp_scan.py`, `csv_audit.py`, `econ_math.py`, `copy_lint.py`, and `ledger_report.py` (unmeasured by unseen model runs yet; `31/31` unit tests and `14/14` sandboxed fixture proofs pass); offline synthetic fixtures on one host/model family only | [How it works and how it did](docs/skills/ads-receipts.md) |
| [video-receipts](skills/video-receipts/SKILL.md) | Edit, assemble, reframe, caption, master, package, or audit videos across raw footage, FFmpeg, HyperFrames, Remotion, Manim, and NLE timelines | On 3 brand-new unseen `holdout-2` fixtures (final `1.0.0`, frozen SHA-256 `da5f81d3...`, `agy` `gemini-helium-medium` worker / blind `gemini-4-neon-high` judge, `repeat=1`), cleared all 9/9 bars as the **only config at 100% recall, 0 traps, and 0 false alarms**: **10/10 (100%) planted, 5/5 (100%) blockers, 3/3 `MEDIA_STOP`, 0/5 traps hit, 0 false alarms, 2 sev off, 3/3 `video.py` runs, 204.7K tokens, 187s**, plus **20/20 TP / 12/12 TN (`0` FP) trigger accuracy** — beating `ffmpeg_skill` (`9/10`, `2/5` traps, `5` FA, `234.8K` tokens, `278s`), `hyperframes` (`9/10`, `2/5` traps, `6` FA, `4` sev off, `227.0K` tokens, `257s`), and `no_skill` (`9/10`, `2/5` traps, `7` FA, `170.7K` tokens, `277s`), finishing `27–33%` faster with fewer tokens than both competitor skills. Also hit **10/10 (100%) planted, 6/6 (100%) blockers** on earlier pre-fix `holdout-1` (`2/4` traps, `3` FA total vs. `7–10` FA for baselines; `3` vs. `5–8` FA on `holdout-04`) and **30/30 (100%), 0/5 traps, 0 FA** across the 8-case dev suite (`488s` vs. `532s` for `no_skill` at `25/30`). Over-rated 2 `high` FFmpeg findings as `blocker` on `holdout2-03`; single-repeat offline synthetic fixtures on one host/model only | [How it works and how it did](docs/skills/video-receipts.md) |

Each skill's page says how it works, how it was tested, and where it falls short.

## Install

Install one skill:

```sh
npx skills add yourcodebuddy-in/skills --skill review-receipts
```

Or choose from a list:

```sh
npx skills add yourcodebuddy-in/skills
```

This uses the open [skills CLI](https://github.com/vercel-labs/skills), which needs Node 22.20 or later. Add `-g` to install for all your projects. To install by hand, copy a folder from `skills/` into your agent's skills folder, such as `.claude/skills/` or `.agents/skills/`.

Each skill stands alone, so install only the ones you want.

## Repo layout

```text
skills/<name>/          What users install. Copied whole, so it stays small
docs/skills/<name>.md   Each skill's page: how it works and how it did
evals/<name>/           How each skill is measured, and the full results. Never installed
docs/BENCHMARKING.md    How we measure a skill, and what we learned doing it
template/               Starting point for a new skill
scripts/                Repo checks
workspace/              Local run data. Git-ignored
```

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) says how to add or change a skill.

## License

[MIT](LICENSE). Third-party notices are in [NOTICE.md](NOTICE.md).
