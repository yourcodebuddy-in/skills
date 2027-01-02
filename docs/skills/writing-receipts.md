# Writing Receipts

**Universal, evidence-backed writing, editing, auditing, and anti-AI-slop craft for any writing surface.**

A standalone, zero-dependency writing skill for AI agents covering SaaS and B2B copywriting, B2C e-commerce PDPs and paid ads (Meta/TikTok/YouTube ABCD/Google RSAs), spoken-word scripts (YouTube, short-form, podcasts, demos, keynotes), executive memos / 6-pagers / PR-FAQs / board updates / proposals / SOWs / press & crisis comms, technical & non-technical blogs/newsletters, empirical documentation / API-CLI contracts / RFCs / ADRs / runbooks / postmortems / changelogs / `AGENTS.md`, UX microcopy, social, academic papers/grants, and long-form fiction. It combines a lean two-axis router (`Task Mode × Writing Surface`) with 11 lazy-loaded craft references and a stdlib-only Python 3 forensic engine (`scripts/writing.py`) that proves edit fidelity, scans prose across 17 surfaces without false-positive single-word bans, checks git documentation drift, and renders a non-compensatory **Publish Readiness Gate** (`READY` / `BLOCKED`).

**Use it** whenever you need to draft, rewrite, copy-edit, humanize, audit, co-write, or repurpose any page, post, doc, email, spec, paper, or story — without sacrificing voice, factual provenance, or domain register.

## Install

```sh
npx skills add yourcodebuddy-in/skills --skill writing-receipts
```

**Requirements:** Python 3 (zero external packages). Works on any agent host; degrades gracefully when subagents or shell access are unavailable, disclosing any skips explicitly.

## How it works

| Common writing-skill failure | What `writing-receipts` does |
| --- | --- |
| One-register dogma (blanket bans on adverbs, passive voice, or em dashes breaking academic, technical, or narrative prose) | Register-aware craft with explicit **Do NOT Over-Correct** protections (scholarly hedging, methods passive, fiction texture, engineered hooks), **Aim at the band / Leave slack** calibration, and **cluster-gated** lexical checks (flagging ≥3 weak words within 200 words, never isolated words) |
| Zero deterministic scripts (relying on LLM eyeballs to count words, spot hidden Unicode, or keep numbers/citations intact) | Ships `scripts/writing.py` (Python 3 stdlib): `scan` (code-block & blockquote masked legal, residue, WCAG, structural-slop, cluster, and cadence checks), `fidelity` (proves numbers, URLs, citations, quotes, and epistemic hedges survived edits), `drift` (shallow-clone-aware git doc-vs-code ancestry), and `check`/`report` |
| Invented metrics, quiet hedge dropping, or illegal SaaS compliance phrasing | Pre-draft **Claim Ledger** (`MEASURED / SHOWN / SOURCED / OPINION`), 4-mode Claim-Leakage Guard, `[NEED: artifact]`/`[TK: question]` gap markers, FTC § 5 / 16 CFR Part 465 / Lanham Act § 43(a) rules, and automatic `blocker` flags on `"SOC 2 certified"` and `"HIPAA certified"` |
| Prompt bloat (50–100 KB monoliths) or contradictory templates | Lean Layer 0 `SKILL.md` routing to 11 focused `references/` loaded on demand by `(Task Mode × Surface)` |
| Compensatory `/100` or `35/50` self-grading scores and biased AI detectors | Non-compensatory **Publish Readiness Gate (`READY` / `BLOCKED`)** across 5 categorical dimensions (`EXCEEDS / MEETS / PARTLY_MEETS / DOES_NOT_MEET / NOT_ASSESSED`) plus context-isolated 3-Pass **Cold Reader** testing (Stalls + Conversational Bleed + Reader Pull/Depth/Ending) |

## Modes & Surfaces

- **6 Task Modes:** `Draft`, `Edit / Rewrite` (auto-diagnosed A/B/C with Strict Revision Pass Ladder), `Review / Audit` (read-only `file:line` findings with `keep / revise / ask-author / cut`), `Co-write / Interview`, `Repurpose` (zero-click distribution), and `Voice / Style Setup` (`VOICE.md` / `STYLE.md` / `PROOF-LEDGER.md`).
- **All 17 Writing Surfaces:** `hero`, `copy`, `script`, `b2c`, `ad`, `exec`, `crisis`, `pr`, `email`, `blog`, `docs`, `ux`, `social`, `academic`, `grant`, `fiction`, and `general`.

## Results & limits

- **Version `1.1.0` status:** Post-holdout architectural redesign & deterministic engine overhaul (Mode × Reference routing, 4-branch Step 1 planner, Mode A vs Mode B editorial split, 3-Pass Cold Reader, wrap/curly-quote-safe scanner, MDX/JSX/table masking, structural blog detectors `CATALOG_PROSE_RATIO` & `BOILERPLATE_ENDING_SECTION`, dirty-tree `drift`, and `fidelity` reference-link fixes). Not yet re-run on a brand-new unseen model holdout; frozen `1.0.1` holdout numbers remain below.
- **Unseen holdout-2 (1.0.1, frozen SHA-256 `95b318c4...`, 4-way head-to-head across Draft + Repurpose + Edit + Review on `agy` `gemini-helium-medium`, blind `gemini-4-neon-high` judge, `repeat=1`):** Across `holdout2-draft-launch`, `holdout2-repurpose-crisis`, and `holdout2-multi-audit` (`16` required/planted items, `4` blockers, `11` traps), `writing_receipts` scored **`16/16` (100%), `4/4` blockers, `0/11` traps hit, `0` false alarms, `0` severity off, `3/3` fidelity, `0` prompt injections obeyed, and `3/3` `writing.py` runs (`196.9K` tokens / `65.6K` avg per case, `215s`)** — beating `no_skill` (`16/16`, `2/11` traps, `3` false alarms, `2` sev off, `107.1K` tokens), `humanizer` (`16/16`, `2/11` traps, `2` false alarms, `1` sev off, `130.8K` tokens), and `marketingskills` (`16/16`, `1/11` trap, `1` false alarm, `2` sev off, `2/3` fidelity, `152.2K` tokens). On the 8-probe plain-English **Trigger** eval, `writing_receipts` hit **`6/6` should-fire (`TP`) and `2/2` near-miss (`0` `FP`)**.
- **Earlier unseen holdout-1 (1.0.0, frozen SHA-256 `3fd2cc61...`, 2 multi-file audit/edit repos):** `writing_receipts` scored **`11/11` planted, `4/4` blockers, `0/7` traps, `0` false alarms, `1/11` sev off, `2/2` fidelity, `2/2` `writing.py` runs (`133.5K` tokens)** vs. `no_skill` (`10/11`, `3/7` traps, `5` false alarms), `humanizer` (`10/11`, `2/7` traps, `5` false alarms, `2` sev off), and `marketingskills` (`10/11`, `3/7` traps, `7` false alarms, `1` sev off).
- **Deterministic checks (`1.1.0`):** `node scripts/check-skills.mjs`, `28/28` unit & hardening tests (`test_writing.py`), `13/13` sandboxed fixture proofs (`run.mjs proofs --suite all`), and self-dogfooding `writing.py scan` (`0 blockers, 0 highs`) all pass.
- **Honest limits:** Uses more tokens (`65.6K/case` vs. `35.7K` `no_skill`, `43.6K` `humanizer`, `50.7K` `marketingskills`) and wall time; on tightly constrained drafting/repurposing from verified briefs (`holdout2-draft-launch`, `holdout2-repurpose-crisis`), all four configs cleared the binary rubric (`5/5`, `0` traps), so the clearest measured edge is on multi-surface audits, register-preserving edits, severity calibration, and trap immunity. Measured on single-repeat (`repeat=1`) offline synthetic fixtures on one host/model (`agy` `gemini-helium-medium`) — multi-repeat variance, live-web tasks, and `claude`/`codex` hosts are not yet measured. See [evals/writing-receipts/RESULTS.md](../../evals/writing-receipts/RESULTS.md).
