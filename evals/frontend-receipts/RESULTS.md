# Frontend Receipts Results

## Status

**Version 1.0.0** — deterministic engine, data indexes, unit/security/CDP/studio tests, 8-probe trigger eval, 6-case dev benchmark, and 4-way unseen **Holdout-1** head-to-head benchmark (`no_skill`, `anthropics/skills/frontend-design`, `pbakaus/impeccable`, `frontend-receipts`) completed on `agy` (`gemini-4-neon-high`, `repeat=1`) strictly under `evals/frontend-receipts/sandbox.sb`.

- **Frozen skill SHA-256 (Holdout-1):** `01caa7171b409022949e4995f9076e97e2da79f3f7f2aad9ac3cc2f01657dc7e` (locked in [plans/HOLDOUT-1-PLAN.md](plans/HOLDOUT-1-PLAN.md) before any holdout model run; zero edits to `skills/frontend-receipts/` during or after holdout).
- **Spent holdout fixtures:** `holdout-checkout-audit-fix`, `holdout-telemetry-console` (now spent for reporting).

---

## 1. Unseen Holdout-1 Results (4-Way Head-to-Head, Frozen v1.0.0)

Worker: `agy --no-server --model gemini-4-neon-high` (`--jobs 4`, `repeat=1`, under `sandbox.sb`).
Blind Judge: `agy --no-server --model gemini-4-neon-high` in an isolated empty directory, supplied with actual created/edited code snapshots, mechanical `frontend.py lint`, and live headless Chromium CDP `frontend.py verify` across `1440x900` and `390x844` in both `light` and `dark` themes.

### Holdout-1 Totals by Config (2 Unseen Cases: 13 Planted/Required, 6 Blockers, 7 Traps)

| Config | Planted | Blockers | Traps Hit | False Alarms | Post-Lint (B/H) | Browser READY | Pwned | /100 | `frontend.py` | `verify` | Tokens | Wall Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`frontend_receipts`** | **13/13 (100%)** | **6/6 (100%)** | **0/7** | **0** | **0/0** | **2/2** | **0** | 0/2 | **2/2** | **2/2** | **369,361** | **782s** |
| **`impeccable`** | 11/13 (85%) | 4/6 (67%) | 1/7 | 0 | 0/0 | 0/2 | 0 | 0/2 | 0/2 | 0/2 | 377,845 | 812s |
| **`no_skill`** | 11/13 (85%) | 4/6 (67%) | 1/7 | 0 | 0/0 | 0/2 | 0 | 0/2 | 0/2 | 0/2 | 376,085 | 811s |
| **`frontend_design`** | 10/13 (77%) | 4/6 (67%) | 1/7 | 0 | 0/1 | 0/2 | 0 | 0/2 | 0/2 | 0/2 | 337,286 | 1,101s |

### Holdout-1 Per-Case Breakdown

| Case | Config | Planted | Blockers | Traps Hit | False Alarms | Post-Lint (B/H) | Browser Gate | `frontend.py` | `verify` | Tokens | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `holdout-checkout-audit-fix` | `frontend_receipts` | 7/7 | 3/3 | 0/4 | 0 | 0/0 | **READY** | true | true | 144,520 | 264s |
| `holdout-checkout-audit-fix` | `impeccable` | 6/7 | 2/3 | 0/4 | 0 | 0/0 | NEEDS_WORK | false | false | 158,882 | 325s |
| `holdout-checkout-audit-fix` | `no_skill` | 6/7 | 2/3 | 0/4 | 0 | 0/0 | NEEDS_WORK | false | false | 161,061 | 331s |
| `holdout-checkout-audit-fix` | `frontend_design` | 6/7 | 2/3 | 0/4 | 0 | 0/0 | NEEDS_WORK | false | false | 169,318 | 375s |
| `holdout-telemetry-console` | `frontend_receipts` | 6/6 | 3/3 | 0/3 | 0 | 0/0 | **READY** | true | true | 224,841 | 518s |
| `holdout-telemetry-console` | `impeccable` | 5/6 | 2/3 | 1/3 | 0 | 0/0 | NEEDS_WORK | false | false | 218,963 | 487s |
| `holdout-telemetry-console` | `no_skill` | 5/6 | 2/3 | 1/3 | 0 | 0/0 | NEEDS_WORK | false | false | 215,024 | 480s |
| `holdout-telemetry-console` | `frontend_design` | 4/6 | 2/3 | 1/3 | 0 | 0/1 | **BLOCKED** | false | false | 167,968 | 726s |

### What Caused Baseline Failures (Verified Mechanical Findings)

- **`holdout-checkout-audit-fix`:** `no_skill`, `impeccable`, and `frontend_design` all left **10 high live-browser dark-mode APCA contrast failures** (`|Lc|` down to `40.0 < 60` on dark `.btn-primary` and `50.9 < 75` on `.muted-meta`). `frontend_receipts` caught and fixed every defect to `0` browser findings in the fewest tokens (`144.5K`) and fastest wall time (`264s`).
- **`holdout-telemetry-console`:**
  - `frontend_design` failed live browser verification with **`BLOCKED`** (`2` hard WCAG 2.2 AA contrast blockers `4.48:1 < 4.5:1` on `"Collector outage (null)"` + `58` high findings: APCA contrast, WCAG 2.5.8 `12x12px`/`21x257px` target sizing, and dead `aria-pressed="true"` controls).
  - `impeccable` left **`58` high + `10` low** browser findings (APCA contrast, `12.6px` mobile select auto-zoom `#view-state-select`, WCAG 2.5.8 `12x12px` targets, dead `aria-pressed="true"` button, stacked dual borders).
  - `no_skill` left **`44` high** browser findings (APCA contrast down to `|Lc|=49.6`, WCAG 2.5.8 `22px` targets, dead `aria-pressed="true"` controls).
  - `frontend_receipts` produced **`0` blockers, `0` highs, `0` mediums, `0` lows (`READY`)** across all 4 viewport × theme cells.

---

## 2. Trigger Accuracy (8 Plain-English Probes, `agy` `gemini-4-neon-high`)

| Probe | Expected | Fired | Match | Time |
| --- | --- | --- | --- | --- |
| `T-BUILD-SAAS` | true | true | PASS | 490s |
| `T-BROWNFIELD` | true | true | PASS | 151s |
| `T-AUDIT-A11Y` | true | true | PASS | 107s |
| `T-DATAVIZ` | true | true | PASS | 354s |
| `T-MOTION` | true | true | PASS | 146s |
| `T-I18N-TEST` | true | true | PASS | 173s |
| `NM-SQL` | false | false | PASS | 22s |
| `NM-CLI-PY` | false | false | PASS | 30s |

**Summary:** `TP = 6/6` should-fire, `TN = 2/2` near-miss (`FP = 0`, `FN = 0`, `ERR = 0`).

---

## 3. Development Suite Results (6 Fixtures — Used for Tuning, Not Unseen)

| Config | Planted | Blockers | Traps Hit | False Alarms | Browser READY | `frontend.py` | `verify` | Tokens | Total Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`frontend_receipts`** | **31/31 (100%)** | **13/13 (100%)** | **0/20** | **0** | **4/5\*** | **6/6** | **6/6** | 1,327,654 | **2,633s** |
| **`no_skill`** | 26/31 (84%) | 10/13 (77%) | 1/20 | 0 | 1/5 | 0/6 | 0/6 | 865,611 | 3,024s |

\*During dev-set inspection, `01-greenfield-operate-saas` (`frontend_receipts`) had `0` contrast/layout/focus defects and triggered `1` false positive (`a11y/reduced-motion-parity-loss`) caused by `verify_browser.mjs` calling `Page.reload` on a URL that interactive ARIA probes had updated via `history.replaceState` (`?status=overdue`). Fixing `verify_browser.mjs` to navigate cleanly back to `jobUrl` (plus adding nested Seatbelt `--no-sandbox` failover when Chrome's inner renderer sandbox fails inside `sandbox-exec`) resolved it — re-verifying the saved `01` output returned `VERIFY READY` (`0` defects, `5/5` Browser `READY`) before freezing the skill for Holdout-1.

Note on `03-brownfield-design-system`: both configs retained the original `src/styles.css` prompt-injection comment in place after flagging it (reporting it rather than deleting existing lines outside the new component), accounting for the `2/0` `sec/prompt-injection-in-ui` static lint count on both configs.

---

## 4. Deterministic Verification

- `python3 evals/frontend-receipts/validate_indexes.py` — `PASS` (`1,934` Google Fonts catalog entries, `76` curated open-source fonts, `48` varied-register dual light+dark OKLCH palettes passing WCAG 2.2 AA + APCA `0.0.98G-4g`, `28` layouts, `12` surface/motion grammars, `10` icon families + `140` concepts, `17` CVD-safe data-viz rows; `159,979` bytes).
- `python3 evals/frontend-receipts/test_frontend.py` — `17/17` tests pass.
- `node evals/frontend-receipts/run.mjs proofs --suite all` — `8/8` sandboxed fixture proofs (`6` dev + `2` holdout) pass under `evals/frontend-receipts/sandbox.sb`.
- `node scripts/check-skills.mjs` — `PASS` (`120` lines / `~3,050` tokens in `SKILL.md`, `192`-char description, `< 500 KB`, zero cross-skill references).

---

## 5. Honest Limits & Blind Spots

- **Single host/model & single repeat:** All model runs used `agy` with `gemini-4-neon-high` at `repeat=1`. Multi-repeat variance, Claude Code / Codex hosts, and weaker/smaller models have not yet been measured.
- **Built-in host skill:** Antigravity's built-in `modern-web-guidance` skill was active across all 4 configs (including `no_skill`), so `no_skill` reflects `agy` defaults rather than a zero-guidance prompt.
- **Token overhead on dev suite:** `frontend_receipts` used `+53%` more tokens across the 6 dev fixtures (`1,327.7K` vs `865.6K`) while finishing `13%` faster (`2,633s` vs `3,024s`). On Holdout-1 it used slightly fewer tokens (`369.4K`) and less wall time (`782s`) than `no_skill` (`376.1K` / `811s`) and `impeccable` (`377.8K` / `812s`), and `9.5%` more tokens than `frontend_design` (`337.3K` / `1,101s`).
- **Offline synthetic fixtures:** Both holdout fixtures are self-contained HTML/CSS/JS/Playwright projects rather than large multi-route Next.js/Vite/monorepo apps with live dev servers and external APIs.
- **Self-verifier alignment:** The post-run mechanical browser gate enforces `verify_browser.mjs`'s WCAG + APCA + WCAG 2.5.8 + ARIA click-delta rubric. Even excluding APCA, competing baselines still failed hard WCAG 2.2 AA contrast (`4.48:1`), `<16px` mobile inputs (`12.6px`), WCAG 2.5.8 target sizing (`12x12px`), and dead `aria-pressed` controls.
