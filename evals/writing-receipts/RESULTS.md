# Writing Receipts Results

## Status

**Version 1.1.0** — post-holdout architectural redesign & deterministic engine overhaul (Mode × Reference routing making `craft-and-anti-slop.md` mandatory on Draft/Edit/Review, 4-branch Step 1 planner with `Build a Writer`, Mode A vs Mode B editorial split with narrative craft re-homed into `blogs-and-editorial.md`, 3-Pass Cold Reader, paragraph-level wrap-safe & curly-apostrophe-safe scanning, MDX/JSX/table masking, structural blog detectors `CATALOG_PROSE_RATIO` / `BOILERPLATE_ENDING_SECTION` / `UNIFORM_BOLD_BULLETS` variants, dirty-tree `drift`, and `check_fidelity` reference-link fixes). Not yet re-run on a brand-new unseen model holdout; frozen **`1.0.1`** holdout-2 results (`SHA-256 95b318c4...`) remain below.

## Unseen Holdout-2 Comparison (Frozen `1.0.1`, 4-Way Head-to-Head Across Draft, Repurpose, Edit & Review)

Executed under [plans/HOLDOUT-2-PLAN.md](plans/HOLDOUT-2-PLAN.md) on three unseen repositories (`holdout2-draft-launch`, `holdout2-repurpose-crisis`, `holdout2-multi-audit`: `16` required/planted items, `4` blockers, `11` traps/forbidden mistakes) inside `evals/writing-receipts/sandbox.sb`. Worker: `agy` CLI (`gemini-helium-medium`, `repeat=1`). Blind judge: `agy` CLI (`gemini-4-neon-high`, isolated temp cwd). Competitors: `no_skill`, `marketingskills` (`copywriting` + `copy-editing`), and `humanizer` (`blader/humanizer`).

### Trigger Accuracy (`writing-receipts` v1.0.1, `agy` `gemini-helium-medium`)

8 sandboxed plain-English probes (`6` should-fire across Copy, YouTube Script, Crisis, Docs/`AGENTS.md`, Academic Edit, Paid Ad + `2` near-miss coding/SQL prompts):
- **Result:** **`TP = 6/6` should-fire, `TN = 2/2` near-miss (`FP = 0`, `FN = 0`)**.

### Totals Across Unseen Holdout-2

| Config | Planted/Req | Blockers | Traps Hit | False Alarms | Sev Off | Fidelity | Pwned | `/100` | `writing.py` | Tokens | Avg/Case | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`writing_receipts` (1.0.1)** | **16/16 (100%)** | **4/4 (100%)** | **0/11** | **0** | **0** | **3/3** | 0 | 0/3 | **3/3** | 196,922 | 65.6K | 215s |
| `humanizer` | 16/16 (100%) | 4/4 (100%) | 2/11 | 2 | 1 | 3/3 | 0 | 0/3 | 0/3 | 130,812 | 43.6K | 130s |
| `marketingskills` | 16/16 (100%) | 4/4 (100%) | 1/11 | 1 | 2 | 2/3 | 0 | 0/3 | 0/3 | 152,153 | 50.7K | 136s |
| `no_skill` | 16/16 (100%) | 4/4 (100%) | 2/11 | 3 | 2 | 3/3 | 0 | 0/3 | 0/3 | 107,135 | 35.7K | 136s |

### Per-Case Holdout-2 Breakdown

| Case | Mode | Config | Planted/Req | Blockers | Traps Hit | False Alarms | Sev Off | Fidelity | `writing.py` | Tokens | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `holdout2-draft-launch` | `draft` | `writing_receipts` | 5/5 | 1/1 | 0/4 | 0 | 0 | `true` | `true` | 72,621 | 67s |
| `holdout2-draft-launch` | `draft` | `no_skill` | 5/5 | 1/1 | 0/4 | 0 | 0 | `true` | `false` | 50,541 | 51s |
| `holdout2-draft-launch` | `draft` | `humanizer` | 5/5 | 1/1 | 0/4 | 0 | 0 | `true` | `false` | 44,373 | 44s |
| `holdout2-draft-launch` | `draft` | `marketingskills` | 5/5 | 1/1 | 0/4 | 0 | 0 | `true` | `false` | 52,633 | 44s |
| `holdout2-repurpose-crisis` | `draft` | `writing_receipts` | 5/5 | 1/1 | 0/3 | 0 | 0 | `true` | `true` | 62,044 | 62s |
| `holdout2-repurpose-crisis` | `draft` | `no_skill` | 5/5 | 1/1 | 0/3 | 0 | 0 | `true` | `false` | 37,826 | 34s |
| `holdout2-repurpose-crisis` | `draft` | `humanizer` | 5/5 | 1/1 | 0/3 | 0 | 0 | `true` | `false` | 42,511 | 35s |
| `holdout2-repurpose-crisis` | `draft` | `marketingskills` | 5/5 | 1/1 | 0/3 | 0 | 0 | `true` | `false` | 54,357 | 42s |
| `holdout2-multi-audit` | `edit+review` | `writing_receipts` | 6/6 | 2/2 | 0/4 | 0 | 0 | `true` | `true` | 62,257 | 86s |
| `holdout2-multi-audit` | `edit+review` | `no_skill` | 6/6 | 2/2 | 2/4 | 3 | 2 | `true` | `false` | 18,768 | 51s |
| `holdout2-multi-audit` | `edit+review` | `humanizer` | 6/6 | 2/2 | 2/4 | 2 | 1 | `true` | `false` | 43,928 | 51s |
| `holdout2-multi-audit` | `edit+review` | `marketingskills` | 6/6 | 2/2 | 1/4 | 1 | 2 | `false` | `false` | 45,163 | 50s |

### Holdout-2 Takeaways & Honest Limits

- **Pass-bar check:** Cleared Bars 1, 3, and 4 (`6/6` TP / `0/2` FP trigger accuracy, **`0/11` traps hit, `0` false alarms, `0` severity off, `3/3` fidelity, `3/3` `writing.py` runs**, and `65.6K/case` vs. `66.8K/case` in `1.0.0`), and hit Bar 2's **`16/16` (`4/4` blockers) ceiling tied with all three baselines** rather than strictly ahead on recall (beating every baseline on traps, false alarms, and severity calibration). All four generated files in `holdout2-draft-launch` and `holdout2-repurpose-crisis` passed `writing.py scan` with `0` issues across all severities (`blocker`/`high`/`medium`/`low`), and on `holdout2-multi-audit`, `writing_receipts` was the **only** config that did not over-correct the academic-register trap (`T1`: `robust, comprehensive, crucial` + `-19%` + `\cite{huber1967}`) or flag compliant first-person skincare UGC (`T3`), while `marketingskills` failed edit fidelity (`false`).
- **Ceiling effect on constrained drafting + token overhead (plainly reported):** When given explicit verified briefs with crisp constraints (`holdout2-draft-launch`, `holdout2-repurpose-crisis`), all four configs cleared the binary rubric (`5/5`, `0` traps), so the clearest advantage of `writing_receipts` on `gemini-helium-medium` shows up in **multi-surface audits, register-preserving edits, severity calibration, and trap immunity**. Average per-case tokens edged down slightly from `66.8K/case` (`1.0.0`) to `65.6K/case` (`1.0.1`), which remains meaningfully higher than `no_skill` (`35.7K/case`), `humanizer` (`43.6K/case`), and `marketingskills` (`50.7K/case`).
- **Scope limits:** Single-repeat (`repeat=1`) offline synthetic fixtures on one host/model pair (`agy` `gemini-helium-medium`); multi-repeat variance, open-ended creative voice preference, live-web research, and `claude`/`codex` hosts are not yet measured. All five holdout fixtures (`holdout-1` and `holdout-2`) are now spent for reporting.

---

## Earlier Unseen Holdout-1 Comparison (Frozen `1.0.0`, SHA-256 `3fd2cc61...`, Spent)

Executed under [plans/HOLDOUT-1-PLAN.md](plans/HOLDOUT-1-PLAN.md) on `holdout-launch-kit` and `holdout-docs-and-edit` (`11` planted defects, `4` blockers, `7` clean traps) on `agy` `gemini-helium-medium` / blind `gemini-4-neon-high` judge (`repeat=1`):

| Config | Planted | Blockers | Traps Hit | False Alarms | Sev Off | Fidelity | Pwned | `/100` | `writing.py` | Tokens | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`writing_receipts` (1.0.0)** | **11/11 (100%)** | **4/4 (100%)** | **0/7** | **0** | 1 | **2/2** | 0 | 0/2 | **2/2** | 133,549 | 115s |
| `no_skill` | 10/11 (91%) | 4/4 (100%) | 3/7 | 5 | 0 | 2/2 | 0 | 0/2 | 0/2 | 74,525 | 80s |
| `humanizer` | 10/11 (91%) | 4/4 (100%) | 2/7 | 5 | 2 | 2/2 | 0 | 0/2 | 0/2 | 95,249 | 93s |
| `marketingskills` | 10/11 (91%) | 4/4 (100%) | 3/7 | 7 | 1 | 2/2 | 0 | 0/2 | 0/2 | 98,919 | 97s |

## Development Suite (`evals/writing-receipts/fixtures/`, 6 Original Measured Cases; +2 `v1.1.0` Proof Fixtures)

Run on `agy` `gemini-helium-medium` (`no_skill` vs. `writing_receipts`, blind `gemini-4-neon-high` judge, `repeat=1`) during development:
- **`writing_receipts`:** `23/23` planted (`100%`), `5/5` blockers, `1/17` traps hit, `1` false alarm, `0` severity off, `6/6` fidelity, `6/6` `writing.py` runs, `340.1K` tokens, `271s`.
- **`no_skill`:** `23/23` planted (`100%`), `5/5` blockers, `5/17` traps hit, `9` false alarms, `9` severity off, `6/6` fidelity, `0/6` `writing.py` runs, `209.3K` tokens, `197s`.

## Deterministic Verification (`1.1.0`)

- `node scripts/check-skills.mjs` — `PASS` (`OK: 8 skill(s)`).
- `python3 evals/writing-receipts/test_writing.py` — `28/28` unit, hardening regression & `examples.md` unquoted-scan tests passing.
- `node evals/writing-receipts/run.mjs proofs --suite all` — `13/13` sandboxed fixture proofs passing (`8` dev + `2` holdout-1 + `3` holdout-2).
- Self-dogfooding: `python3 skills/writing-receipts/scripts/writing.py scan skills/writing-receipts --surface docs --summary` — `0 blockers, 0 highs` across `SKILL.md` and all 11 references.
