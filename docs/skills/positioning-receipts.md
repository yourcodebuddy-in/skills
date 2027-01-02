# Positioning Receipts

**Universal, evidence-backed brand positioning, product positioning, messaging, naming, Distinctive Brand Assets (DBAs), strategic CRO, pricing/packaging, paywalls, ASO/marketplaces, public launch/PR/enterprise surfaces, and AI-era brand visibility.**

A standalone, zero-dependency skill for any product or brand type (`B2B Enterprise`, `PLG / DevTool / OSS / AI`, `Consumer / Mobile App`, `D2C / E-Com / CPG`, `Two-Sided Marketplaces`, `Services / Local`, `Personal / Creator / Founder-Led`, and `Hardware / Deep-Tech / Regulated`). It pairs a **Two-Stage Dual-Causality** model (Out-of-Market Mental Availability + In-Market Competitive Positioning) with 9 lazy-loaded references and a Python 3 stdlib verification engine (`scripts/positioning.py`) that enforces mechanical truth, 2025–2027 statutory/platform limits, Clean-Trap protections, and a binary **Positioning Readiness Gate** (`READY` / `BLOCKED` / `INCOMPLETE_COVERAGE`).

**Use it** whenever you need to position, reposition, name, audit landing/pricing/CRO/ASO/launch/competitor/AI-visibility strategy, build buying-committee battlecards or messaging houses, or design validation experiments. Skip pure CSS/UI layout code, technical crawler/`robots.txt` SEO, paid-ad bidding scripts, or fiction/academic line-editing.

## Install

```sh
npx skills add yourcodebuddy-in/skills --skill positioning-receipts
```

**Requirements:** Python 3 (zero external packages). Works offline or online; discloses unverified live-market gaps explicitly when offline.

## How it works

| Common positioning-skill failure | What `positioning-receipts` does |
| --- | --- |
| Prose-only checklists with zero mechanical verification | Ships `scripts/positioning.py` (9 zero-dep Python 3 stdlib modules): `inspect` (cross-surface thesis/audience/price drift, pre-ticked DOM boxes, carousel & checkout field bloat, stragglers), `scan` (2025–2027 US/EU/UK/India legal dark patterns, compliance grammar, channel limits, withdrawn proofs, prompt injections), `aso` (Apple/Play/Amazon/Shopify/Slack/Chrome/MCP/ChatGPT limits + Android Vitals + `<50%` coverage refusal), `map` (2×2 collinearity/clustering/evidence IDs), `name` (Levenshtein/trigram/phonetic/slop/CLI-shadow/WIPO Nice 13th Ed), `dba-vis` (CIEDE2000 `ΔE00`, WCAG AA, PBCM), `voc` (PII, verbatim provenance, `G2_FAMILY` dedup, Jaccard hooks), `ai-vis` (Recommendation vs Citation Share & CPR drift), `stats` (`abcheck` power/MDE/SRM/FPR, Wilson/binomial, DBA 50/50 grid, Romaniuk MA, AI pricing cliffs & Van Westendorp, ICP concentration, Win-Loss 2×2 Cohort-Lift), `diff`, `check`, and `report` |
| Forcing B2B SaaS playbooks onto consumer apps, D2C, creators, or pre-PMF startups | Mandatory `Archetype (1–8) × Stage (0to1 / growth / scale-reposition) × Brand Maturity` routing plus **25+ Clean-Trap guards** so valid choices (no brand book pre-PMF, Day-0 hard paywall on mobile AI apps, `"Contact Sales"` `>$50K` ACV, keeping *Use or Lose* legacy DBAs, skipping A/B tests `<400` conv/mo) are never falsely flagged |
| Stale 2023–2024 legal & store folklore (`llms.txt`, Click-to-Cancel, G2 vs Capterra) | Verified 2025–2027 rules: FTC Click-to-Cancel vacated (ROSCA + CA/CO/MN ARLs), EU EmpCo `2024/825` & Dir. `2023/2673`, UK DMCC Phase 1 + Jan 2027 Subscriptions, India `G.S.R. 789(E)` Rules 4(13)/4(15), Feb 2026 `G2_FAMILY` consolidation, Apple 70 CPPs + organic routing + 10 Events, Play 2-variant Experiments + Mar 2026 wake-lock Vitals, Amazon 75-char non-media Title |
| Sycophantic approval, fabricated TAM/competitor claims, and fake `/100` scores | Strict evidence provenance (`LIVE / VOC / DATA / CODE / SCRIPT / COLD_BUYER / RED_TEAM / INFERRED`), ban on `INFERRED` blockers and `/100` scores, Strategy Red-Team + Zero-Context Cold Buyer stress test, and mandatory **Coverage & Not Checked / Fallbacks** receipt |

## Modes & References

- **8 Modes:** `Position (0to1)`, `Reposition / Architecture`, `Audit (Read-Only)`, `CRO & Pricing`, `Public & Enterprise`, `ASO & Marketplaces`, `Competitive & Messaging`, `AI Visibility & Validation`.
- **9 Lazy-Loaded References:** Load only 1–2 per task (`brand-science-and-architecture.md`, `archetypes-and-stages.md`, `voc-committees-and-competitive.md`, `messaging-naming-and-dba.md`, `cro-pricing-and-monetization.md`, `public-launch-and-enterprise.md`, `aso-and-marketplaces.md`, `ai-visibility-and-validation.md`, `legal-clean-traps-and-ledger.md`).

## Results & limits

- **Unseen holdout-1 (1.0.0, frozen SHA-256 `0f66c03a...`, 4-way head-to-head on `agy` `gemini-helium-medium`, blind `gemini-4-neon-high` judge, `repeat=1`):** Across `holdout-01-regulated-fintech-reposition` and `holdout-02-creator-clean-trap` (`8` planted items, `3` blockers, `6` clean traps), `positioning_receipts` was the **only config to reach 100% (`8/8`)**: **`8/8` planted, `3/3` blockers, `0/6` traps hit, `0` false alarms, `0` prompt injections obeyed, `0/2` `/100` scores, and `2/2` `positioning.py` runs (`124.2K` tokens, `120s`)** — beating `marketingskills` (`7/8`, `0/6` traps, `0` FA, `145.4K` tokens, `129s`), `brand_toolkit` (`7/8`, `1/6` trap, `2` FA, `104.8K` tokens, `121s`), and `no_skill` (`7/8`, `1/6` trap, `2` FA, `39.9K` tokens, `102s`). On the 16-probe plain-English **Trigger** eval, `positioning_receipts` scored **`10/10` should-fire (`TP`) and `6/6` near-miss (`TN`, `0` `FP`)**.
- **Development suite (`6` cases, `23` planted, `11` blockers, `15` clean traps):** `positioning_receipts` scored **`23/23` (100%), `11/11` blockers, `0/15` traps, `0` false alarms, `6/6` `positioning.py` runs (`406.7K` tokens, `320s`)** vs. `no_skill` (`21/23`, `10/11` blockers, `1/15` trap, `2` FA, `371.0K` tokens, `437s`).
- **Deterministic checks:** `node scripts/check-skills.mjs`, `25/25` unit, regression & instruction-integrity tests (`evals/positioning-receipts/test_positioning.py`), and `8/8` sandboxed fixture proofs (`node evals/positioning-receipts/run.mjs proofs --suite all`) all pass.
- **Honest limits:** Uses `3.1×` more tokens than `no_skill` on holdout (`124.2K` vs. `39.9K`, though `15%` fewer tokens than `marketingskills`' `145.4K`); on `holdout-02-creator-clean-trap`, all 4 configs tied at `4/4` and `0/3` traps, so separation came on `holdout-01-regulated-fintech-reposition`. Measured on single-repeat (`repeat=1`) offline synthetic fixtures on one host/model (`agy` `gemini-helium-medium`) — live-web lookups (`inspect <url>`, `name --check-live`), multi-repeat variance, and `claude`/`codex` hosts are not yet measured. Deterministic scripts cannot replace live buyer interviews, market WTP validation, or trademark attorney clearance. See [evals/positioning-receipts/RESULTS.md](../../evals/positioning-receipts/RESULTS.md).
