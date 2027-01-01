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

- **Model benchmark status:** **Version 1.0.0 — unmeasured by unseen model runs yet.** Six clean-room development fixtures (`evals/frontend-receipts/fixtures/`) are ready and proven, and comparative model runs against `no_skill` and market frontend skills await explicit budget approval and a locked holdout plan (`evals/frontend-receipts/plans/HOLDOUT-1-PLAN.md`).
- **Deterministic checks:**
  - `python3 evals/frontend-receipts/validate_indexes.py` — `PASS` (`1,934` catalog fonts, `76` curated fonts, `48` dual light+dark OKLCH palettes, `28` layouts, `12` surface/motion grammars, `10` icon families + `140` concepts, `17` CVD-safe data-viz rows; `159,979` bytes).
  - `python3 evals/frontend-receipts/test_frontend.py` — `17/17` tests pass (index validation, brownfield fingerprinting & symlink escape blocking, query negation/serif fallback/diversity/CVD/icon lookup, static defect recall & JSX/regex/XSS hardening, Clean Trap `0` false positives, `--git-diff` equivalent replacements, ledger exfiltration blocking & multiset diff, studio file-exfil blocking, fail-closed Chromium absence, live headless Chromium CDP real-`Tab` `:focus-visible`, hidden-state steps, overlay overflow/height-parity/dual-border/blank-render/landscape checks, and offline Review Studio + Before/After comparison).
  - `node evals/frontend-receipts/run.mjs proofs` — `6/6` sandboxed dev fixture proofs pass under `evals/frontend-receipts/sandbox.sb`.
  - `node scripts/check-skills.mjs` — `PASS` (`120` lines / `~3,050` tokens in `SKILL.md`, `192`-char description, `476,450` bytes across `25` files, `0` cross-skill mentions).
- **Honest limits:** Static lexical linting cannot evaluate arbitrary runtime JS styling or computed cross-element contrast — that requires Tier 2 browser verification (`frontend.py verify`), which requires Node 20+ and a local Chromium binary. Model-run effectiveness, token overhead, and holdout comparisons have not yet been measured. See [evals/frontend-receipts/RESULTS.md](../../evals/frontend-receipts/RESULTS.md).
