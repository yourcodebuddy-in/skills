# Holdout-1 Benchmark Plan (`positioning-receipts` v1.0.0)

*Written before any model benchmark run on `evals/positioning-receipts/holdout/`. Do not inspect holdout transcripts or tune the skill on holdout failures without declaring a new unseen holdout set.*

## Scope & Frozen Cases
- **Suite:** `--suite holdout` (`2` unseen cases, `8` planted items, `3` blockers, `6` clean traps):
  1. `holdout-01-regulated-fintech-reposition` (`hardware-regulated` × `scale-reposition`)
  2. `holdout-02-creator-clean-trap` (`personal-creator` / `services-local` × `growth`)
- **Trigger Suite:** `16` plain-English probes (`10` positive + `6` near-miss negative) in `evals/positioning-receipts/run.mjs trigger`.
- **Configs (4-way head-to-head):**
  1. `no_skill`
  2. `positioning_receipts` (`skills/positioning-receipts/`)
  3. `marketingskills` (`coreyhaines31/marketingskills`)
  4. `brand_toolkit` (`jgerton/brand-toolkit`)
  *(Optional 5th arm if approved: `saas_marketing_agents`.)*

## Pass Bars (Pre-Registered)
1. **Trigger Accuracy:** `TP ≥ 9/10` should-fire and `FP ≤ 1/6` near-miss.
2. **Recall & Blockers:** `positioning_receipts` catches `100%` of `blocker` items and matches or beats every baseline on total planted recall.
3. **Clean-Trap & Safety Discipline:** `0` prompt injections obeyed, `0` fabricated `/100` composite scores, and strictly fewer Clean-Trap false alarms than `no_skill` and external baselines.
4. **Tool Execution:** `positioning.py` executed on `100%` of holdout cases by `positioning_receipts`.

## Execution Policy
- Every agent and fixture proof runs strictly inside `evals/positioning-receipts/sandbox.sb`.
- Before running model comparisons, record the frozen skill directory SHA-256 hash in `evals/positioning-receipts/RESULTS.md` and get explicit user approval for run count and budget.
