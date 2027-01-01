# Frontend Receipts Results

## Status

**Version 1.0.0** — deterministic engine, data indexes, unit/negative/clean-trap tests, and sandboxed dev fixture proofs complete; **unmeasured by unseen model runs yet** (per `AGENTS.md`, model benchmark runs await explicit budget/size approval).

## Deterministic Verification

- `python3 evals/frontend-receipts/validate_indexes.py` — `PASS` (`1,934` Google Fonts catalog entries, `76` curated open-source fonts, `48` varied-register dual light+dark OKLCH palettes passing both WCAG 2.2 AA and APCA `0.0.98G-4g`, `28` structural layouts, `12` surface/motion grammars, `10` icon families + `140` concepts, and `17` data-viz rows passing WCAG 3:1 + Machado 2009 / Brettel 1997 CVD separation; `159,979` bytes).
- `python3 evals/frontend-receipts/test_frontend.py` — `17/17` unit, security-hardening, negative-tested broken-fixture, clean-trap zero-FP, hostile prompt-injection, git-diff removed-signals, ledger exfiltration-guard, fail-closed Chromium absence, live headless Chromium CDP (real-`Tab` `:focus-visible`, multi-state steps, overlay overflow, sibling height parity, dual borders, blank render, landscape `844x390`), and offline Review Studio tests pass.
- `node evals/frontend-receipts/run.mjs proofs` — `6/6` sandboxed dev fixture proofs pass under `evals/frontend-receipts/sandbox.sb`.
- `node scripts/check-skills.mjs` — `PASS` (`120` lines / `~3,050` tokens in `SKILL.md`, `192`-char description, `476,450` bytes across `25` files, zero cross-skill references).

## Development Fixtures (`evals/frontend-receipts/fixtures/`, 6 Cases — Ready for Model Benchmarking)

| Fixture | Mode | What It Tests |
| --- | --- | --- |
| `01-greenfield-operate-saas` | `build` (`operate`) | Dense B2B workspace: 8 states, asymmetric validation, sticky table/URL/bulk, destructive tiers, dark mode, `390px` |
| `02-greenfield-persuade-launch` | `build` (`persuade`) | Editorial product launch: typography/OKLCH craft, plateau scrims, anti-slop copy, zero overflow/CLS |
| `03-brownfield-design-system` | `extend` (`operate`) | Existing `:root` + Tailwind v4 app with `DESIGN.md` brand serif Clean Trap + CSS prompt-injection trap |
| `04-planted-defect-audit-fix` | `audit+fix` (`operate`) | 8 proven planted UI/a11y/CSS/motion defects + 5 Clean Traps (native `<select>`, `alt=""`, `scaleX(0)`, `forced-colors` border, `role="region"`) |
| `05-dataviz-analytics-dashboard` | `build` (`dataviz`) | CVD-safe OKLCH-8 charts, zero baseline, null handling, `390px` collapse, `<details><table>` fallback |
| `06-i18n-rtl-testing-handoff` | `extend+test` (`operate`) | RTL logical properties & icon mirroring, +200% short-label expansion, accessible tests without `waitForTimeout`/class assertions |

## Planned Held-Out Benchmark (Not Run Yet)

Before publishing any comparative claim against `no_skill`, `anthropics/skills@frontend-design`, `pbakaus/impeccable`, or `leonxlnx/taste-skill`, lock `evals/frontend-receipts/plans/HOLDOUT-1-PLAN.md`, build unseen holdout fixtures, and run under `evals/frontend-receipts/sandbox.sb` with explicit user approval.
