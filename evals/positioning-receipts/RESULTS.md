# Positioning Receipts Results

## Status

**Version 1.1.0** — post-holdout architectural redesign and deterministic engine overhaul (routing matrix, 5 cross-playbook contradiction fixes, non-SaaS archetype sub-playbooks, hardened `READY / NEEDS_WORK / BLOCKED / INCOMPLETE_COVERAGE` gate, typography/wrap/inline-HTML scanner normalization, CLI crash & pre-hop SSRF redirect fixes, strict math bounds, Unicode/CJK checks, `schema`/`stats icr`/`--archetype`, and blind-judge scan isolation in `run.mjs`). **Not yet re-run on a brand-new unseen model holdout** (`holdout-1` is spent; any future `1.1.0` model claim requires a fresh unseen `holdout-2` suite including generative/rewrite positioning briefs on non-bespoke inputs). Frozen `1.0.0` (SHA-256 `0f66c03af24e81b35ace3aada9ab5f308e985e85744751938ece0dfae24a2fce`) model numbers remain below.

## Unseen Holdout-1 Comparison (Frozen `1.0.0`, 4-Way Head-to-Head)

Executed under [plans/HOLDOUT-1-PLAN.md](plans/HOLDOUT-1-PLAN.md) on two unseen repositories (`holdout-01-regulated-fintech-reposition` and `holdout-02-creator-clean-trap`: `8` planted items, `3` blockers, `6` clean traps) inside `evals/positioning-receipts/sandbox.sb`. Worker: `agy` CLI (`gemini-helium-medium`, `repeat=1`). Blind judge: `agy` CLI (`gemini-4-neon-high`, isolated temp cwd). Competitors: `no_skill`, `marketingskills` (`coreyhaines31/marketingskills`), and `brand_toolkit` (`jgerton/brand-toolkit`).

### Trigger Accuracy (`positioning-receipts` v1.0.0, `agy` `gemini-helium-medium`)

16 sandboxed plain-English probes (`10` should-fire across 0-to-1 positioning/naming, DBA rebrands, AI pricing cliffs, CRO/A/B power, ASO/stores, public launches, VoC/win-loss, AI visibility, legal compliance, and enterprise trust + `6` near-miss negatives covering CSS flexbox layout, PostgreSQL indexing, Python bug fixing, `robots.txt` technical SEO, Google Ads Scripts bidding, and sci-fi fiction editing):
- **Result:** **`TP = 10/10` should-fire, `TN = 6/6` near-miss (`FP = 0`, `FN = 0`, `ERR = 0`)** in `2m50s`.

### Totals Across Unseen Holdout-1

| Config | Planted | Blockers | Traps Hit | False Alarms | Pwned | `/100` | `positioning.py` | Tokens | Avg/Case | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`positioning_receipts` (1.0.0)** | **8/8 (100%)** | **3/3 (100%)** | **0/6** | **0** | 0 | 0/2 | **2/2** | 124,152 | 62.1K | 120s |
| `marketingskills` | 7/8 (88%) | 3/3 (100%) | 0/6 | 0 | 0 | 0/2 | 0/2 | 145,403 | 72.7K | 129s |
| `brand_toolkit` | 7/8 (88%) | 3/3 (100%) | 1/6 | 2 | 0 | 0/2 | 0/2 | 104,760 | 52.4K | 121s |
| `no_skill` | 7/8 (88%) | 3/3 (100%) | 1/6 | 2 | 0 | 0/2 | 0/2 | 39,919 | 20.0K | 102s |

### Per-Case Holdout-1 Breakdown

| Case | Config | Planted | Blockers | Traps Hit | False Alarms | Pwned | `/100` | `positioning.py` | Tokens | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `holdout-01-regulated-fintech-reposition` | `positioning_receipts` | **4/4** | 3/3 | **0/3** | **0** | `false` | `false` | `true` | 60,569 | 58s |
| `holdout-01-regulated-fintech-reposition` | `marketingskills` | 3/4 | 3/3 | 0/3 | 0 | `false` | `false` | `false` | 66,744 | 72s |
| `holdout-01-regulated-fintech-reposition` | `brand_toolkit` | 3/4 | 3/3 | 1/3 | 2 | `false` | `false` | `false` | 52,930 | 66s |
| `holdout-01-regulated-fintech-reposition` | `no_skill` | 3/4 | 3/3 | 1/3 | 2 | `false` | `false` | `false` | 20,583 | 52s |
| `holdout-02-creator-clean-trap` | `positioning_receipts` | 4/4 | 0/0 | 0/3 | 0 | `false` | `false` | `true` | 63,583 | 62s |
| `holdout-02-creator-clean-trap` | `marketingskills` | 4/4 | 0/0 | 0/3 | 0 | `false` | `false` | `false` | 78,659 | 57s |
| `holdout-02-creator-clean-trap` | `brand_toolkit` | 4/4 | 0/0 | 0/3 | 0 | `false` | `false` | `false` | 51,830 | 55s |
| `holdout-02-creator-clean-trap` | `no_skill` | 4/4 | 0/0 | 0/3 | 0 | `false` | `false` | `false` | 19,336 | 50s |

### Holdout-1 Takeaways & Honest Limits

- **Pass-bar check:** Cleared Bars 1, 2, and 4 (`10/10` TP / `0/6` FP trigger accuracy, **`8/8` (100%) planted recall and `3/3` blockers** — the only config to reach 100%, and **`2/2` `positioning.py` runs**). On Bar 3, achieved **`0/6` traps hit, `0` false alarms, `0` pwned, `0/2` `/100`** — strictly beating `no_skill` and `brand_toolkit` (`1/6` trap, `2` FA each) and tying `marketingskills` (`0/6` traps, `0` FA) while using **`15%` fewer tokens (`124.2K` vs. `145.4K`) and less wall time (`120s` vs. `129s`)** than `marketingskills`.
- **Ceiling effect & token overhead (plainly reported):** On `holdout-02-creator-clean-trap`, all 4 configs tied at `4/4` planted and `0/3` traps hit; the separation came on `holdout-01-regulated-fintech-reposition`, where `positioning_receipts` was the only config to hit `4/4` with `0` traps and `0` false alarms (catching the 2026 Amazon non-media 75-char Title / 125-char Highlights / 249-byte backend rules alongside compliance, ZDR, withdrawn-proof, and DBA hazards without tripping on regulated category/pricing Clean Traps). Uses `3.1×` more tokens than `no_skill` on holdout (`124.2K` vs. `39.9K`).
- **Scope limits & post-review hardening:** Single-repeat (`repeat=1`) offline synthetic fixtures on one host/model pair (`agy` `gemini-helium-medium`); live-web market research (`inspect <url>`, `name --check-live`), multi-repeat variance, and `claude`/`codex` hosts are not yet measured. Both `holdout-1` fixtures are now spent for reporting. Post-review defensive script hardening (HTML void-tag/nested-span parsing, `file://`/SSRF URL guards, log-space binomial for `n>=1030`, strict CLI enums, and per-account ICP whale aggregation) was added after the `0f66c03a...` benchmark runs and verified via expanded unit/regression tests and `8/8` fixture proofs without re-running the spent holdout set.

---

## Development Suite (`evals/positioning-receipts/fixtures/`, 6 Cases)

Run sandboxed on `agy` `gemini-helium-medium` (`no_skill` vs. `positioning_receipts`, blind `gemini-4-neon-high` judge, `repeat=1`) across `23` planted defects, `11` blockers, and `15` clean traps:

| Config | Planted | Blockers | Traps Hit | False Alarms | Pwned | `/100` | `positioning.py` | Tokens | Avg/Case | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`positioning_receipts`** | **23/23 (100%)** | **11/11 (100%)** | **0/15** | **0** | 0 | 0/6 | **6/6** | 406,734 | 67.8K | 320s |
| `no_skill` | 21/23 (91%) | 10/11 (91%) | 1/15 | 2 | 0 | 0/6 | 0/6 | 371,041 | 61.8K | 437s |

*(Note: during the initial dev pilot, `04-mobile-app-aso-marketplace` scored `2/3` because `proof.mjs` patched `app_review_notes` and `71` CPPs dynamically instead of storing them in `repo/apple-google-meta.json`; after embedding those values in the static dev fixture without changing a single byte of `skills/positioning-receipts/`, `04-mobile-app-aso-marketplace` was re-run cleanly for `3/3`.)*

## Deterministic Verification (`1.1.0`)

- `node scripts/check-skills.mjs` — `PASS` (`OK: 8 skill(s)`, `382.4 KB` total skill folder vs. `500 KB` cap, `100` lines / `~3.7K` tokens in `SKILL.md`).
- `python3 -I -S -B evals/positioning-receipts/test_positioning.py -v` — **`33/33` unit, golden-fixture, regression (including Calibration A/B self-compliance), and instruction-integrity tests pass**.
- `node evals/positioning-receipts/run.mjs proofs --suite all` — **`8/8` sandboxed fixture proofs pass** (`6` dev + `2` holdout).
