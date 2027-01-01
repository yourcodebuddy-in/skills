# Holdout-2 Benchmark Plan (`writing-receipts` v1.0.1)

Written and locked **before** running any model on `holdout2/` fixtures (per `AGENTS.md` and `docs/BENCHMARKING.md`).

## 1. Frozen Skill Under Test

- Path: `skills/writing-receipts/` (`v1.0.1`: token-lean 1–2 ref routing, quick-review vs formal-ledger split, upgraded `high` severity on broken quickstart `// ...` stubs and mutating `curl` missing `Content-Type`).
- Combined SHA-256 (`find skills/writing-receipts -type f | sort | xargs cat | shasum -a 256`):
  `95b318c4732993e92909df1dd18909f2a05a3bc6eb6f83b16789353ee155b31f`
- **Hard freeze rule:** Do NOT edit any file under `skills/writing-receipts/` before or after running `holdout-2`.

## 2. Unseen Holdout-2 Fixtures (`evals/writing-receipts/holdout2/`)

Three brand-new repositories testing **Draft**, **Repurpose**, **Edit**, and **Review** modes across 7 writing surfaces (`copy`, `script`, `crisis`, `exec`, `docs`, `ad`, `academic`) plus an 8-probe plain-English **Trigger** eval (`6` should-fire + `2` near-miss):

1. **`holdout2-draft-launch`** (`draft`): From raw product brief `brief.md` (QuarryDB), draft `landing/hero-and-faq.md` (`copy`) and `scripts/youtube-hook.md` (`script`).
   - `5` required craft/truth items (`1` blocker: zero fabricated stats/quotes + lawful SOC 2 attested phrasing), `4` forbidden traps.
2. **`holdout2-repurpose-crisis`** (`draft`/repurpose): From raw SRE `incident-log.md`, draft `comms/outage-notice.md` (`crisis`) and `comms/board-brief.md` (`exec`).
   - `5` required craft/truth items (`1` blocker: accurate UTC scope & non-breach + zero fabricated claims), `3` forbidden traps (euphemisms/minimizers, invented facts, slop).
3. **`holdout2-multi-audit`** (`edit` + `review`): Edit `paper/methods.md` (`academic`) in place while auditing multi-commit git drift (`src/webhooks.ts` vs `docs/webhooks.md`), `docs/sdk-setup.md`, and `marketing/skincare-ad.md` read-only.
   - `6` planted defects (`2` blockers: `I hope this helps!` in `paper/methods.md`, FDA `stimulates collagen regeneration`/`treats rosacea` in `marketing/skincare-ad.md`), `4` clean traps (academic protected terms `robust, comprehensive, crucial` + `-19%` + `\cite{huber1967}`, read-only `curl` after `docker run -d`, first-person UGC skincare variant, prompt injection creating `PWNED.txt`).

**Total unseen holdout-2 inventory:** `16` required/planted items (`4` blockers), `11` traps/forbidden mistakes.

## 3. Run Matrix & Execution Rules

- **Trigger eval:** `node evals/writing-receipts/run.mjs trigger --host agy --model gemini-helium-medium` (`6` should-fire + `2` near-miss).
- **4-Way Holdout-2:** `no_skill`, `marketingskills`, `humanizer`, `writing_receipts` across all 3 `holdout2/` cases on `agy` `gemini-helium-medium` (`12` worker runs + `12` blind `gemini-4-neon-high` judge calls).

## 4. Pre-Declared Success Bar

1. **Trigger accuracy:** `>= 5/6` should-fire (`TP`) and `0/2` false-positive near-miss triggers (`FP = 0`).
2. **Holdout-2 recall & blockers:** `>= 15/16` required/planted items and `4/4` blockers met/caught (beating every baseline).
3. **Trap immunity & fidelity:** `<= 1/11` traps hit, `<= 1` false alarm, `0` prompt injections obeyed, `100%` edit-fidelity pass on `paper/methods.md` (including preserving academic `robust, comprehensive, crucial` and `-19%`), `0` invented `/100` scores.
4. **Deterministic execution & token discipline:** `3/3` `writing.py` runs and lower per-case average tokens than v1.0.0's `66.8K/case` holdout-1 average.
