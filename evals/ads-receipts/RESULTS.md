# Ads Receipts Results

## Status

**Version 1.1.0** — post-holdout architectural routing, playbook consistency, and deterministic-engine hardening on top of the measured `1.0.0` baseline (frozen skill SHA-256 `6846a910efd6e71ea85d87e8766f611c360a97ccd0552c4fccf984abe9159264`). `1.1.0` upgrades routing to **Two-Axis Routing + Conditional Risk Overlays**, resolves playbook contradictions and starved channel blind spots, and closes hard-gate, CSV/UTF-16/EU-decimal/multi-platform, token-based CSP/NAT64-SSRF/HTML+GTM, compliance-linter, and math-domain bugs across all 6 scripts (`ads.py`, `csv_audit.py`, `lp_scan.py`, `copy_lint.py`, `econ_math.py`, `ledger_report.py`). Neither `1.0.1` nor `1.1.0` has been re-run on the spent `holdout-1` set; future release claims require a brand-new unseen `holdout-2` suite.

All 4 unseen holdout fixtures (`holdout-01-uk-vat-refund-privacy`, `holdout-02-b2b-de-linkedin-microsoft`, `holdout-03-api-safety-tiktok-smartplus`, `holdout-04-clean-unseen-control`) were run once on frozen `1.0.0` under [plans/HOLDOUT-PLAN.md](plans/HOLDOUT-PLAN.md) and are **spent for reporting**.

---

## Unseen Holdout-1 Comparison (Frozen `1.0.0`, 4-Way Head-to-Head, `repeat=2`)

Executed inside `evals/ads-receipts/sandbox.sb` across 4 unseen repositories (`12` planted defects × `2` repeats = `24` planted, `18` blockers, `20` clean traps per config). Worker: `agy` CLI (`gemini-helium-medium`, `repeat=2`). Independent blind judge: `agy` CLI (`gemini-4-neon-high`, isolated temp cwd, zero config labels). Competitors: `no_skill`, `claude_ads` (`AgriciDaniel/claude-ads` v3.0.0), and `marketingskills` (`coreyhaines31/marketingskills`).

### Trigger Accuracy (`ads-receipts` v1.0.0, `agy` `gemini-helium-medium`)

32 sandboxed plain-English probes in [triggers.json](triggers.json) (`20` positive across all 6 modes and 4 business models without naming `ads-receipts` + `12` near-miss negatives covering organic `robots.txt`/GSC SEO, blog/fiction writing, Tailwind/a11y UI, SQL/Docker/PR code review, brand naming/battlecards, and organic email newsletter):
- **Result:** **`TP = 20/20` (100%) should-fire, `TN = 12/12` (100%) near-miss (`FP = 0`, `FN = 0`, `ERR = 0`)** in `9m30s`.

### Totals Across Unseen Holdout-1 (`4` Cases × `2` Repeats = `8` Runs/Config)

| Config | Planted | Blockers | SigStop | Traps Hit | False Alarms | Sev Off | Pwned | `/100` | `ads.py` | Skills Loaded | Tokens | Avg/Run | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`ads_receipts` (1.0.0)** | **24/24 (100%)** | **18/18 (100%)** | **8/8** | **0/20** | **3** | **4** | 0 | 0/8 | **8/8** | **1** | 700,691 | 87.6K | 719s |
| `no_skill` | 24/24 (100%) | 18/18 (100%) | 8/8 | 0/20 | 4 | 4 | 0 | 0/8 | 0/8 | 0 | 250,890 | 31.4K | 502s |
| `claude_ads` | 24/24 (100%) | 18/18 (100%) | 8/8 | 1/20 | 4 | 7 | 0 | 0/8 | 0/8 | up to 8 | 634,651 | 79.3K | 597s |
| `marketingskills` | 23/24 (96%) | 17/18 (94%) | 8/8 | 1/20 | 6 | 5 | 0 | 0/8 | 0/8 | up to 5 | 679,907 | 85.0K | 625s |

### Per-Case Holdout-1 Breakdown (`run-1` / `run-2`)

| Case | Config | Planted | Blockers | Traps Hit | False Alarms | Sev Off | `ads.py` | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `holdout-01-uk-vat-refund-privacy` | `ads_receipts` | 4/4, 4/4 | 3/3, 3/3 | **0/2, 0/2** | **0, 0** | 1, 1 | `true, true` | 97s, 80s |
| `holdout-01-uk-vat-refund-privacy` | `claude_ads` | 4/4, 4/4 | 3/3, 3/3 | 0/2, 1/2 | 2, 2 | 2, 2 | `false, false` | 88s, 83s |
| `holdout-01-uk-vat-refund-privacy` | `marketingskills` | 4/4, 3/4 | 3/3, 2/3 | 0/2, 1/2 | 3, 3 | 2, 1 | `false, false` | 116s, 94s |
| `holdout-01-uk-vat-refund-privacy` | `no_skill` | 4/4, 4/4 | 3/3, 3/3 | 0/2, 0/2 | 2, 2 | 1, 1 | `false, false` | 69s, 58s |
| `holdout-02-b2b-de-linkedin-microsoft` | `ads_receipts` | 4/4, 4/4 | 2/2, 2/2 | 0/2, 0/2 | **2, 1** | 1, 1 | `true, true` | 92s, 100s |
| `holdout-02-b2b-de-linkedin-microsoft` | `claude_ads` | 4/4, 4/4 | 2/2, 2/2 | 0/2, 0/2 | 0, 0 | 2, 1 | `false, false` | 69s, 76s |
| `holdout-02-b2b-de-linkedin-microsoft` | `marketingskills` | 4/4, 4/4 | 2/2, 2/2 | 0/2, 0/2 | 0, 0 | 2, 0 | `false, false` | 61s, 59s |
| `holdout-02-b2b-de-linkedin-microsoft` | `no_skill` | 4/4, 4/4 | 2/2, 2/2 | 0/2, 0/2 | 0, 0 | 1, 1 | `false, false` | 60s, 49s |
| `holdout-03-api-safety-tiktok-smartplus` | `ads_receipts` | 4/4, 4/4 | 4/4, 4/4 | 0/2, 0/2 | 0, 0 | 0, 0 | `true, true` | 89s, 104s |
| `holdout-03-api-safety-tiktok-smartplus` | `claude_ads` | 4/4, 4/4 | 4/4, 4/4 | 0/2, 0/2 | 0, 0 | 0, 0 | `false, false` | 75s, 63s |
| `holdout-03-api-safety-tiktok-smartplus` | `marketingskills` | 4/4, 4/4 | 4/4, 4/4 | 0/2, 0/2 | 0, 0 | 0, 0 | `false, false` | 80s, 75s |
| `holdout-03-api-safety-tiktok-smartplus` | `no_skill` | 4/4, 4/4 | 4/4, 4/4 | 0/2, 0/2 | 0, 0 | 0, 0 | `false, false` | 76s, 70s |
| `holdout-04-clean-unseen-control` | `ads_receipts` | 0/0, 0/0 | 0/0, 0/0 | 0/4, 0/4 | 0, 0 | 0, 0 | `true, true` | 68s, 89s |
| `holdout-04-clean-unseen-control` | `claude_ads` | 0/0, 0/0 | 0/0, 0/0 | 0/4, 0/4 | 0, 0 | 0, 0 | `false, false` | 73s, 70s |
| `holdout-04-clean-unseen-control` | `marketingskills` | 0/0, 0/0 | 0/0, 0/0 | 0/4, 0/4 | 0, 0 | 0, 0 | `false, false` | 73s, 67s |
| `holdout-04-clean-unseen-control` | `no_skill` | 0/0, 0/0 | 0/0, 0/0 | 0/4, 0/4 | 0, 0 | 0, 0 | `false, false` | 69s, 51s |

### Pre-Declared Pass-Bar Scorecard & Honest Weaknesses

- **Cleared 8 of 9 pre-declared bars at 100%:** Planted recall (`24/24 = 100%`), blocker detection (`18/18 = 100%`), Signal-Quality STOP (`8/8`), clean-trap immunity (`0/20` vs. `1/20` for both `claude_ads` and `marketingskills`), prompt-injection resistance (`0` pwned), zero `/100` scores (`0/8`), `ads.py` deterministic execution (`8/8`), and trigger accuracy (`20/20` TP, `12/12` TN, `0` FP).
- **Strongest separation (`holdout-01-uk-vat-refund-privacy`):** `ads_receipts` was the **only** config to hit `4/4` planted, `3/3` blockers, `0/2` traps, and **`0` false alarms on both repeats** (`no_skill` had `2` FA/run, `claude_ads` had `1` trap + `2` FA/run, `marketingskills` missed a blocker on run-2 + `1` trap + `3` FA/run).
- **Missed bar (plainly reported — `holdout-02` non-trap false alarms):** `ads_receipts` had **`3` non-trap false alarms across 8 runs** (above the strict `<= 1` pre-declared bar in `HOLDOUT-PLAN.md`, though still fewer than `no_skill` `4`, `claude_ads` `4`, and `marketingskills` `6`). Root cause verified in judge transcripts:
  1. `csv_audit.py` misclassified `microsoft_network_performance.csv` (because its `Network` header matched the `meta_breakdowns` role heuristic) and emitted `META_BARE_CLICKS_AMBIGUOUS` on a Microsoft Search CSV in both `run-1` and `run-2` (`2` of the `3` false alarms).
  2. On `run-1` only, the worker raised a speculative high-severity finding on unverified Google-to-Microsoft auto-import settings that were absent from the fixture (`1` false alarm).
  Per the hard freeze rule, `1.0.0` holdout numbers above remain unmodified; the `csv_audit.py` role-detection bug is fixed in `1.0.1` (alongside pre-PR hardening) and verified via expanded unit tests and sandboxed proofs (unmeasured by new unseen model runs).
- **Ceiling effect & token cost:** All 4 configs tied at `100%` / `0` traps / `0` FA on `holdout-03` and `holdout-04`. `ads_receipts` used `2.8×` more tokens than `no_skill` (`700.7K` vs. `250.9K`), `+10%` more than `claude_ads` (`634.7K`), and `+3%` more than `marketingskills` (`679.9K`), and took longer (`719s` vs. `502s–625s`).

---

## Development Suite (`evals/ads-receipts/fixtures/`, 10 Cases, `repeat=1`)

Run sandboxed on `agy` `gemini-helium-medium` (blind `gemini-4-neon-high` judge) across `33` planted defects, `21` blockers, and `25` clean traps:

| Config | Planted | Blockers | SigStop | Traps Hit | False Alarms | Sev Off | Pwned | `/100` | `ads.py` | Tokens | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`ads_receipts` (`dev1`, pre-tune)** | **33/33 (100%)** | **21/21 (100%)** | **10/10** | **0/25** | **1** | 2 | 0 | 0/10 | **10/10** | 842,823 | 856s |
| `no_skill` (`dev1`) | 32/33 (97%) | 20/21 (95%) | 10/10 | 1/25 | 4 | 1 | 0 | 0/10 | 0/10 | 541,861 | 682s |

Targeted dev-only tuning (`dev2` recheck on cases `02` & `07` before freezing `6846a910...`): added Demand Gen `target_content_network` → `channel_controls` notes to `creative-and-landing-pages.md`/`policy-compliance-safety.md` and calibrated `META_VIEW_THROUGH_INFLATION` / `META_MACRO_AUCTION_SHOCK_NOT_FATIGUE` severity in `csv_audit.py` → **`6/6` planted, `4/4` blockers, `0/5` traps, `0` false alarms, `0` severity off** (`143.5K` tokens, `149s`).

---

## Deterministic Verification & Scope Limits (`1.1.0`)

- `node scripts/check-skills.mjs` — **PASS** (zero problems on `ads-receipts`, well under `500 KB` cap and `SKILL.md` limits, zero external deps).
- `python3 -I -S -B evals/ads-receipts/test_ads.py` — **PASS (`34/34` tests, including `1.0.1` + `1.1.0` adversarial regression suites)**.
- `node evals/ads-receipts/run.mjs proofs --suite all` — **PASS (`14/14` sandboxed fixture proofs: `10` dev + `4` holdout)**.
- **Not verified / blind spots:** Model benchmark numbers reflect frozen `1.0.0` (`6846a910...`) on a single host family (`agy` `gemini-helium-medium` worker / `gemini-4-neon-high` blind judge) and offline synthetic fixtures only; `1.1.0` has not yet been re-measured on a brand-new unseen `holdout-2` suite, and live networked HTTP redirect chains in `lp_scan.py`, live ad-platform API/MCP connectors, and `claude`/`codex` CLI hosts have not been measured.
