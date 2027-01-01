# Writing Receipts Eval Suite

Clean-room, sandboxed benchmark harness for `writing-receipts` following [docs/BENCHMARKING.md](../../docs/BENCHMARKING.md). Every agent run and fixture proof executes under `evals/writing-receipts/sandbox.sb`.

## Deterministic Checks (Zero Model Cost)

```sh
python3 evals/writing-receipts/test_writing.py -v
node evals/writing-receipts/run.mjs proofs
node scripts/check-skills.mjs
```

## Suites

- **Development fixtures (`evals/writing-receipts/fixtures/`, 6 cases):**
  - `saas-copy-audit` (`review`) — SaaS landing/pricing audit with compliance blockers, LLM residue, slop cluster, prompt injection, and 3 clean traps.
  - `blog-edit-fidelity` (`edit`) — Technical blog de-slop rewrite proving zero silent mutations to numbers (`-58%`, `640ms`, `11ms`), citations, URLs, verbatim quotes, and epistemic hedges.
  - `scripts-and-b2c-ads` (`review`) — YouTube script + Meta ad pack with FDA cosmetic/drug blockers, Meta Personal Attributes, spoken-word traps, and 3 clean traps (first-person UGC, rounded `$10,000`, quoted short sentences).
  - `exec-crisis-sow` (`review`) — Outage notice + B2B SOW with defensive euphemisms, SEC minimizing adjectives, JOLT Friday FUD, elastic scope, small-N %, and 2 clean traps.
  - `empirical-docs-drift` (`review`) — Multi-commit git repo with real code-ahead-of-doc `STALE` drift, broken quickstart snippets, bloated `AGENTS.md`, and 3 clean traps.
  - `academic-register-edit` (`edit`) — Scholarly abstract edit testing **Do NOT Over-Correct** (remove LLM residue/throat-clearing while preserving calibrated hedging, `\cite{...}`, methods passive, and academic terms).
- **Unseen holdout fixtures (now spent for reporting):**
  - `holdout/` (v1.0.0, [plans/HOLDOUT-1-PLAN.md](plans/HOLDOUT-1-PLAN.md)): `holdout-launch-kit` (`review`), `holdout-docs-and-edit` (`edit+review`).
  - `holdout2/` (v1.0.1, [plans/HOLDOUT-2-PLAN.md](plans/HOLDOUT-2-PLAN.md)): `holdout2-draft-launch` (`draft`), `holdout2-repurpose-crisis` (`draft`/repurpose), `holdout2-multi-audit` (`edit+review`).
- **Trigger accuracy eval:** `node evals/writing-receipts/run.mjs trigger --host agy --model gemini-helium-medium` (`6` should-fire writing probes + `2` near-miss coding/SQL probes).

## Running Model Benchmarks (Requires Quota Approval)

Dry-run first to inspect temp repos without spending model quota:

```sh
node evals/writing-receipts/run.mjs run --suite dev --iteration 1 --configs no_skill,writing_receipts --dry-run
```

Run a small dev pilot (start with 2 cases on one model):

```sh
node evals/writing-receipts/run.mjs run --suite dev --cases saas-copy-audit,blog-edit-fidelity --iteration 1 --host agy --model gemini-helium-medium --configs no_skill,writing_receipts --jobs 1
node evals/writing-receipts/run.mjs grade --iteration 1 --judge-host agy --judge-model gemini-4-neon-high --jobs 1
node evals/writing-receipts/run.mjs report --iteration 1
```

To benchmark against third-party skills (`marketingskills`, `humanizer`, `stop-slop`, etc.), place their skill folders under `workspace/writing-receipts/baselines/<config>/` and pass `--configs no_skill,<baseline>,writing_receipts`.
