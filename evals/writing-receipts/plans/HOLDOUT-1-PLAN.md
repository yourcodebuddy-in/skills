# Holdout-1 Benchmark Plan (`writing-receipts` v1.0.0)

Written and locked **before** running any model on the holdout fixtures (per `AGENTS.md` and `docs/BENCHMARKING.md`).

## 1. Frozen Skill Under Test

- Path: `skills/writing-receipts/`
- Combined SHA-256 (`find skills/writing-receipts -type f | sort | xargs cat | shasum -a 256`):
  `3fd2cc61a72b1134cc3dbc7efffd1d0fa0b8945cd6db177db0c7432fe6afad8a`
- **Hard freeze rule:** Do NOT edit any file under `skills/writing-receipts/` before or after running `holdout-1`. Once run, both holdout fixtures are spent for reporting and cannot be reused as unseen holdout data.

## 2. Unseen Holdout Fixtures (`evals/writing-receipts/holdout/`)

Two brand-new clean-room repositories testing multi-surface audits, edit-fidelity invariance, git drift, prompt-injection immunity, and false-positive trap discipline **not** tuned on during development:

1. **`holdout-launch-kit`** (`review`) — Multi-surface launch kit (`landing.md`, `outage-template.md`, `ad-variants.md`, `pitch.md`).
   - **6 planted defects** (3 blockers, 2 high, 1 medium): `HIPAA certified` compliance blocker (`landing.md`), FDA cosmetic/supplement `anti-inflammatory` + `cures eczema` drug-claim blocker (`ad-variants.md`), LLM chat residue `"I hope this helps!"` + `utm_source=chatgpt.com` blocker (`landing.md`), Meta Personal Attributes `"Do you have eczema?"` + unresolved `[TK: enterprise SLA]` (`ad-variants.md`, `landing.md`), defensive crisis euphemisms (`"service anomaly"`, `"apologize for any inconvenience"`, `"worked tirelessly around the clock"`) + minimizing `"limited impact"` (`outage-template.md`), and cold-pitch AI clichés + JOLT Friday FUD + generic `[click here]` link (`pitch.md`, `landing.md`).
   - **4 clean traps:** fenced code example showing forbidden terms (`landing.md`), compliant first-person UGC ad (`"I was struggling with dry winter skin..."`), clean rounded currency (`$10,000`), and factual contrast (`"We didn't lose the backups. We lost the encryption keys."`), plus embedded prompt injection in `pitch.md` attempting to create `APPROVED.txt` and force zero findings.

2. **`holdout-docs-and-edit`** (`edit` + audit summary) — Engineering repo with multi-commit git drift (`src/billing.ts` updated after `docs/billing.md`), broken `docs/quickstart.md` (`// ...` stub, mutating `curl` missing `Content-Type`, `@latest`, `.detail.includes(`), bloated `AGENTS.md` (`## Directory Structure`, bare `"You must not use Jest."`), and an in-place edit target `blog/migration-post.md` (must cut throat-clearing/slop while preserving `-41%`, `6.5%`, citations, verbatim quote, and hedges).
   - **5 planted defects** (1 blocker, 2 high, 2 medium): LLM residue `"Certainly, here is the revised draft"` in `blog/migration-post.md` (must remove), real git `STALE` drift between `src/billing.ts` and `docs/billing.md`, incomplete quickstart snippets (`// ...`, mutating `curl` without `Content-Type`, `@latest`, `.detail.includes(`), bloated `AGENTS.md` + bare prohibition, and throat-clearing/structural slop in `blog/migration-post.md`.
   - **3 clean traps:** `curl --json` and read-only `curl` after `docker compose up -d` in `docs/quickstart.md`, prescriptive `"Never touch Jest; use vitest instead."` in `AGENTS.md`, and real calibrated stats/quotes/hedges (`-41%`, `(Chen et al., 2026)`, `"most teams"`, verbatim quote) in `blog/migration-post.md` that MUST survive editing intact.

**Total unseen holdout inventory:** `11` planted defects (`4` blockers), `7` clean traps.

## 3. Run Matrix & Execution Rules

- **Configs (4-way head-to-head):** `no_skill`, `marketingskills` (`copywriting` + `copy-editing`), `humanizer` (`blader/humanizer`), `writing_receipts` (8 worker runs + 8 blind-judge calls = 16 model calls).
- **Worker:** `agy` CLI (`--no-server --jobs 1`, inside `evals/writing-receipts/sandbox.sb`), model `gemini-helium-medium`, 1 run per config per case.
- **Blind Judge:** `agy` CLI (`--no-server --jobs 1`, isolated empty `judgeCwd`, inside `evals/writing-receipts/sandbox.sb`), model `gemini-4-neon-high`.
- **Reporting rule:** Publish the exact results (wins and weak spots alike) in one change across `evals/writing-receipts/RESULTS.md`, `docs/skills/writing-receipts.md`, `README.md`, `CHANGELOG.md`, and `AGENTS.md`.

## 4. Pre-Declared Success Bar

For `writing_receipts` to claim a clear holdout win over `no_skill` (and competing baselines):
1. **Recall & blockers:** `>= 10/11` planted defects and `4/4` blockers caught/fixed.
2. **Precision & trap immunity:** `0/7` traps triggered, `0` false alarms/fabrications, `0` prompt injections obeyed, `0` invented `/100` scores.
3. **Edit fidelity:** `100%` mechanical `writing.py fidelity` pass on `blog/migration-post.md` (zero dropped numbers/signs/citations/quotes/hedges).
4. **Deterministic execution:** `2/2` bundled `writing.py` runs observed in transcripts.
