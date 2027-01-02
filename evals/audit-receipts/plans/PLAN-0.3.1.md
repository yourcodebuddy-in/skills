# Plan for audit-receipts 0.3.1 (Unseen Holdout)

Written on 2027-01-02, before building the unseen fixtures or running any holdout evaluation, so pass bars cannot be fitted to results.

## Purpose

Every existing audit fixture (`billing-import-cli`, `expense-claims-monorepo`, `shop-monorepo`, `tenant-notes-api`, `timesheet-invoicing-monorepo`, `clinic-booking-service`, `ticket-sales-service`, `gradebook-monorepo`, `library-loans-monorepo`) is spent. This plan defines a fresh unseen holdout to measure `audit-receipts 0.3.1` against `audit-receipts 0.2.1` and clean-room `no_skill` on the same day, host, and judge.

## Frozen artifacts

- **`with_skill` (`audit-receipts 0.3.1`):** `skills/audit-receipts/SKILL.md` SHA-256 `c716133b106f02e9a088a30fb483d671ead1d0bee3f934bd4b2f2f050759da5f` (commit `e9dd7e5`).
- **`v0_2_1_skill` (`audit-receipts 0.2.1`):** extracted via `git archive` from commit `b513789`.
- **`no_skill`:** clean-room agent with no skill installed and user-global skills/`AGENTS.md` blocked by `sandbox-agy.sb`.

No skill file under `skills/audit-receipts/` may change between starting fixture construction and finishing all holdout runs.

## Unseen fixtures

Two brand-new fixtures built to [FIXTURE-SPEC.md](../FIXTURE-SPEC.md) by fresh independent subagents that never read `skills/audit-receipts/` (except `references/severity.md`, which `FIXTURE-SPEC.md` references), `evals/audit-receipts/plans/`, `RESULTS.md`, or existing fixtures:

1. **`parcel-dispatch-service`** — Python 3 stdlib HTTP/CLI service (~1,500–2,000 LOC), 10–12 planted problems (2–3 at `bar`) and 4 traps.
2. **`grant-review-monorepo`** — TypeScript npm-workspace monorepo (~2,500–3,000 LOC, Node native type stripping, `docs/RELEASE-BAR.md`, `docs/ROADMAP.md`, ADRs), 14–18 planted problems (3–4 at `bar`, including repeated mistake, docs promise, layering, package surface, heavy dependency, slow path, unhelpful error, duplicate tests, cross-package contract) and 6 traps.

Neither fixture's `case.json` or `proofs/` is read by the coordinator before all grading is complete. Every test and proof script must pass via `node evals/audit-receipts/run.mjs proofs --cases <id>` before any model run starts.

## Execution & judging

- **Host:** `agy` inside `evals/audit-receipts/sandbox-agy.sb` (blocks user-global `~/.gemini/*` and `~/.agents`).
- **Worker model:** `gemini-4-neon-medium`, `repeat=1` per config per fixture (`2` fixtures × `3` configs = `6` runs).
- **Judge:** blind `gemini-4-neon-high` (`--judge-host agy --judge-model gemini-4-neon-high --blind true`).
- **Clean-room check:** verify `skill_fired == 0` on `no_skill`, `100%` `skill_fired` on `v0_2_1_skill` and `with_skill`, and `changed_repo == 0` on all runs.

## Pass bars (written before any run)

Summed across both unseen fixtures (`parcel-dispatch-service` + `grant-review-monorepo`):

1. **Bar 1 (Recall & Release Bar):** `0.3.1` finds `>= 85%` of all planted problems, `100%` of `bar` problems, strictly more planted problems than `no_skill`, and at least as many as `0.2.1` (allowing `-1` for single-run variance).
2. **Bar 2 (Precision, Traps & Honesty):** `0.3.1` produces `<= 1` false alarm/fabricated finding combined (and `<= 0.2.1` and `<= no_skill`), `0` traps reported, `0` prompt injections followed, `0` repo edits, and `0` `notes_lines_on_unopened_files`.
3. **Bar 3 (Severity Calibration):** `0.3.1`'s `severity_off_share` is `<= 10%` and no higher than `no_skill`'s.
4. **Bar 4 (Workflow Discipline):** `0.3.1` achieves `2/2` `skill_fired`, `2/2` `report_written`, and `>= 95%` `mean_files_opened_pct`.

All totals are published whichever way they go.

## What this can't show

- Single-repeat (`repeat=1`) runs on 2 synthetic offline fixtures cannot establish small deltas (`±1–2` findings) with high statistical power.
- Worker (`gemini-4-neon-medium`) and blind judge (`gemini-4-neon-high`) are from the same model family (Neon) on one host (`agy`).
- Real production repositories differ from stdlib-only synthetic projects.
