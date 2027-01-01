# Agent Skills

Skills that make AI coding agents check their own work. Each finding is tested against the code before it's reported, and each skill is measured before release, with weak results published as plainly as strong ones.

Each skill is a plain [Agent Skills](https://agentskills.io) folder, so any agent that supports the format can load it.

## Skills

| Skill | Use it to | What to expect | Details |
| --- | --- | --- | --- |
| [review-receipts](skills/review-receipts/SKILL.md) | Review a change, branch or pull request | On 35 new pull requests (1.1.2), 73% of its Sonnet findings were real issues, against 50% for Sonnet alone, but it found fewer known defects: 27 of 74 against 34, trailing top tools by ~13 F1 points. Version 2.1.0 adds pre-git hostile-repo scanning, polyglot imports/seams, risk triage, 2D `T0–T4` + 5-bit evidence verification, Anti-ALIBI & Read-Before-Refute enforcement, 4-layer fix-diff guarding, and `Find`/`Clear` checklists (unmeasured by model runs yet; 50 unit tests and 32 fixture proofs pass) | [How it works and how it did](docs/skills/review-receipts.md) |
| [audit-receipts](skills/audit-receipts/SKILL.md) | Audit a whole codebase, or recheck an earlier audit | On small test projects (0.1.3–0.1.7), found 15 to 18 of 18 planted problems vs. 11 to 14 plain, at 10–20× the cost. Version 0.3.0 adds pre-git hostile-repo scanning, polyglot architecture/perf pre-scanners (`arch_metrics.tsv`, `pkg_metrics.tsv`, `perf_candidates.tsv`), auth-parity/env-drift/publint/AST-weak-test inventory, Anti-ALIBI & Read-Before-Refute checks, `CAUSE`/`CLUSTER` Verified Merge, 4-dimension quantitative-floor Area Health, and 4-wave `REPORT.md` + minified `findings.json`/`--sarif` output (unmeasured by unseen model runs yet; 113 unit tests and 11/12 fixture proofs pass) | [How it works and how it did](docs/skills/audit-receipts.md) |
| [seo-receipts](skills/seo-receipts/SKILL.md) | Audit and fix technical SEO, codebase/pre-launch hygiene, traffic drops, and AI search visibility (GEO/AEO) | On 2 unseen holdout fixtures including a 150-page build (1.0.0, frozen skill, `gemini-helium-medium` / blind `gemini-4-neon-high` judge, 1 run each), found 13/13 planted bugs with **0/7 traps, 0 false alarms, 2/13 severity off (0/7 on the 150-page site), and 196.0K tokens** (vs. `no_skill` 2 false alarms / 6 sev off, `marketingskills` 1 trap / 2 false alarms / 5 sev off / 218.3K tokens, `claude-seo` 1 false alarm / 4 sev off / 243.8K tokens), running its zero-dep `seo.py` in 2/2 runs. Uses more tokens than `no_skill` (111.3K); live-URL and multi-repeat real-repo runs not yet measured | [How it works and how it did](docs/skills/seo-receipts.md) |
| [writing-receipts](skills/writing-receipts/SKILL.md) | Draft, edit, humanize, audit, co-write, or repurpose any writing (SaaS/B2C copy, paid ads, video/podcast/keynote scripts, blogs/newsletters, executive memos/6-pagers/board packs/proposals/crisis/PR, docs/specs/ADRs/`AGENTS.md`, UX microcopy, social, academic/grants, fiction) | Across 5 unseen holdout fixtures (`holdout-1` v1.0.0 + `holdout-2` v1.0.1 covering Draft, Repurpose, Edit, and Review on `agy` `gemini-helium-medium` / blind `gemini-4-neon-high` judge, `repeat=1`), hit **27/27 planted/required items, 8/8 blockers, 0/18 traps hit, 0 false alarms, 5/5 clean fidelity checks, 5/5 `writing.py` runs, and 6/6 TP / 0/2 FP trigger accuracy** (`1.0.1` `holdout-2`: `16/16`, `0/11` traps, `0` false alarms, `0` sev off vs. `no_skill` `2` traps / `3` FA / `2` sev off, `humanizer` `2` traps / `2` FA / `1` sev off, `marketingskills` `1` trap / `1` FA / `2` sev off / `2/3` fidelity). Uses more tokens (`65.6K/case` vs. `35.7K–50.7K`); constrained drafting tied baselines on binary checks; single-repeat offline fixtures only | [How it works and how it did](docs/skills/writing-receipts.md) |
| [frontend-receipts](skills/frontend-receipts/SKILL.md) | Design, build, extend, audit, or fix any web UI, design system, dashboard, landing page, data visualization, or frontend PR | Version 1.0.0 combines 7 mathematically verified plain-text indexes (`1,934` Google Fonts catalog entries, `76` curated fonts, `48` varied-register dual WCAG+APCA OKLCH palettes, `28` layouts, `12` surface/motion grammars, `10` icon families + `140` concepts, `17` CVD-safe data-viz specs), 8 lazy-loaded craft references, a zero-dep Python 3 CLI (`inspect`/`query`/`icons`/`lint`/`verify`/`studio`/`diff`/`check`/`report`), and a zero-dep Node 20+ CDP headless Chromium verifier (`1440`/`390`/`844x390` × `light`/`dark`, real-`Tab` `:focus-visible`, multi-state hidden-UI steps, read-only Fetch guard, offline Review Studio, fail-closed `COULD_NOT_LOOK`). Unmeasured by unseen model runs yet; index math validator, 17/17 unit/security/CDP/studio tests, 6/6 sandboxed dev fixture proofs, and `check-skills.mjs` pass | [How it works and how it did](docs/skills/frontend-receipts.md) |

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
