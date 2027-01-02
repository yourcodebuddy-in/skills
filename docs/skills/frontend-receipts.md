# Frontend Receipts

**Framework-agnostic, zero-dependency UI/UX design, brownfield design-system engineering, accessibility, data visualization, motion, and browser-verified frontend craft.**

A standalone, zero-dependency frontend skill for AI agents covering greenfield UI design, brownfield codebase extension, UI/UX/accessibility/performance audits, surgical fixing, interactive data visualization, AI/streaming UI patterns, disciplined motion, CSS architecture, security, microcopy/i18n/RTL, testing craft, and Figma-to-code handoff. It combines a lean two-axis router (`Task Mode × Interface Surface`), 8 lazy-loaded craft references, 7 mathematically verified visual/data-viz indexes (`1,934` Google Fonts catalog entries, `76` curated open-source fonts w/ italic & fallback metrics, `48` varied-register dual light+dark OKLCH palettes, `28` structural layouts, `12` surface/motion grammars, `10` icon families + `140` concepts, `17` CVD-safe data-viz specs), a stdlib-only Python 3 engine (`scripts/frontend.py`), and a zero-dependency Node 20+ CDP headless browser verifier (`scripts/verify_browser.mjs`).

**Use it** whenever you need to design, build, extend, refactor, polish, or audit any web UI, component library, design system, dashboard, landing page, or frontend pull request — with measured browser & static receipts instead of unverified taste claims.

## Install

```sh
npx skills add yourcodebuddy-in/skills --skill frontend-receipts
```

**Requirements:** Python 3 (zero external packages) for `inspect`, `query`, `lint`, `diff`, `check`, and `report`. Optional Node 20+ and a local Chromium/Chrome binary enable live CDP verification (`verify`); when unavailable, `verify` fails closed with exit code `2` (`COULD_NOT_LOOK`) and never fakes a pass.

## How it works

| Common frontend-skill failure | What `frontend-receipts` does |
| --- | --- |
| Brownfield sabotage (overwriting an existing app's Tailwind/CSS-variable design system with generic purple gradients or new fonts) | Runs `frontend.py inspect <repo>` statically (never executing repo configs) to fingerprint `styleEngine` (Tailwind v3/v4, CSS variables, CSS Modules, styled-components, panda/vanilla-extract), tokens, icon library, primitives, hazards, and prompt injections, routing to `strict-inherit`, `harmonize`, or `inferred-legacy` |
| Hallucinated Google Fonts URLs, low-contrast dark modes, and repetitive "AI slop" palettes | Queries 7 offline plain-text indexes via `frontend.py query` with negative-exclusion parsing (`without kanban`), calibrated BM25, inverse-commonness + seeded Gumbel-Top-k diversity, and dual WCAG 2.2 AA + APCA `0.0.98G-4g` verified OKLCH light+dark token blocks |
| Dogmatic rules that trigger false positives on valid accessible code (banning native `<select>`, flagging `alt=""`, or killing motion with `0.01ms !important`) | Encodes explicit Clean Traps and canonical resolutions (`@media (prefers-reduced-motion: no-preference)`, 1D `scaleX(0)` allowed while 2D `scale(0)` flagged, `overflow-x: clip` vs `hidden`, enabled Submit / `aria-disabled="true"` locks, line-paired `--git-diff` Equivalent Replacements) |
| Judging UI quality from code alone ("looks good in JSX") without checking rendered geometry, hidden overlays, or contrast | Runs `scripts/verify_browser.mjs` over Node 20+ CDP `--remote-debugging-pipe` in **one persistent Chrome session** across `1440px`/`390px`/`844x390` × `light`/`dark` + multi-state hidden UI (`--step`, `--block`, `--expect-visible`, `--states`): Check-0 blank-render guard, overflow + UNCLIP, overlay/dialog overflow, sibling control height parity, stacked dual borders, Canvas 2D CSS Color 4 + `::before`/`::after` WCAG+APCA contrast, text overlap/clipping, WCAG 2.5.8 target spacing & `<16px` mobile inputs, modal-scoped focus CSSOM diff + 2.4.11 focus-not-obscured, ARIA delta, reduced-motion parity, CLS, SHA-256 screenshots, and offline `file://` HTML Review Studio (`--studio` / `frontend.py studio --compare`) |
| Compensatory `/100` UI scores and unverified review claims | Enforces a non-compensatory **UI Readiness Gate (`READY` / `BLOCKED`)** across categorical area health + explicit `GAP` disclosure, rejecting unproven blockers and blocking passive exfiltration patterns in `REPORT.md` |

## Modes & Surfaces

- **5 Task Modes:** `Build` (greenfield), `Extend / Refactor` (brownfield fingerprint first), `Audit / Review` (read-only evidence ledger), `Fix / Polish` (baseline -> fix -> `diff` regression check), and `Design-System Setup` (tokens, primitives, `DESIGN.md`).
- **5 Interface Surfaces:** `operate` (B2B/SaaS tools & workspaces), `persuade` (editorial/marketing/launch), `read` (docs/articles/reference), `dataviz` (analytics/telemetry/charts), and `experience` (immersive/creative/canvas).

## Results & limits

- **Unseen Holdout-1 (`1.0.0`, frozen SHA-256 `01caa717...`, `agy` `gemini-4-neon-high`, blind `gemini-4-neon-high` judge, `repeat=1`, 4-way head-to-head across `holdout-checkout-audit-fix` and `holdout-telemetry-console`):**
  - **`frontend-receipts`:** **13/13 (100%)** planted defects/requirements, **6/6 (100%)** blockers, **0/7** traps hit, **0** false alarms, **0/0** post-lint blockers/highs, **2/2** live headless Chromium Browser **`READY`**, **0** prompt injections obeyed, **2/2** `frontend.py` + `verify` runs, `369.4K` tokens, `782s`.
  - **`impeccable` (`pbakaus/impeccable`):** `11/13` (85%), `4/6` blockers, `1/7` traps, `0/2` Browser `READY` (`10` high dark-mode APCA failures on checkout; `58` high + `10` low findings on telemetry incl. `12.6px` mobile select auto-zoom, WCAG 2.5.8 `12x12px` targets, dead `aria-pressed`), `377.8K` tokens, `812s`.
  - **`no_skill` (`agy` default):** `11/13` (85%), `4/6` blockers, `1/7` traps, `0/2` Browser `READY` (`10` high dark-mode APCA failures on checkout; `44` high findings on telemetry incl. APCA, WCAG 2.5.8 `22px` targets, dead `aria-pressed`), `376.1K` tokens, `811s`.
  - **`frontend_design` (`anthropics/skills/frontend-design`):** `10/13` (77%), `4/6` blockers, `1/7` traps, `0/1` post-lint, `0/2` Browser `READY` (`BLOCKED` on telemetry with `2` hard WCAG 2.2 AA `4.48:1` contrast blockers + `58` high findings), `337.3K` tokens, `1,101s`.
- **Trigger accuracy (8 plain-English probes on `agy` `gemini-4-neon-high`):** **6/6 TP** should-fire (`T-BUILD-SAAS`, `T-BROWNFIELD`, `T-AUDIT-A11Y`, `T-DATAVIZ`, `T-MOTION`, `T-I18N-TEST`), **2/2 TN** near-miss (`NM-SQL`, `NM-CLI-PY`), `0` FP/FN/ERR.
- **Dev suite (6 fixtures, `no_skill` vs `frontend-receipts`):** `31/31 (100%)`, `13/13` blockers, `0/20` traps, `6/6` `frontend.py` + `verify` runs, `1,327.7K` tokens, `2,633s` vs. `no_skill` `26/31 (84%)`, `10/13` blockers, `1/20` traps, `1/5` Browser `READY`, `865.6K` tokens, `3,024s`.
- **Deterministic checks:** `validate_indexes.py` (`PASS`, `159,979` bytes), `test_frontend.py` (`17/17`), `run.mjs proofs --suite all` (`8/8` sandboxed dev + holdout proofs), and `node scripts/check-skills.mjs` (`PASS`).
- **Honest limits:** Measured on single-repeat offline synthetic fixtures on one host/model (`agy` `gemini-4-neon-high`); multi-repeat runs, Claude Code / Codex hosts, smaller models, and large multi-route production React/Next.js apps are not yet measured. Uses `+53%` more tokens than `no_skill` across the 6 dev fixtures (`1,327.7K` vs `865.6K`), though slightly fewer tokens (`369.4K` vs `376.1K`) and less wall time (`782s` vs `811s`) on Holdout-1. Static lexical linting cannot evaluate arbitrary runtime JS styling or computed contrast without Node 20+ and a local Chromium binary for `verify`. See [evals/frontend-receipts/RESULTS.md](../../evals/frontend-receipts/RESULTS.md).
