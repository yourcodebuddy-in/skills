# Ads Receipts

**Paid-acquisition audits, tracking QA, unit economics, creative forensics, and spend-safety checks that show their receipts.**

A standalone, zero-dependency performance-marketing skill for AI coding agents across Google Ads, Meta Ads, TikTok Ads, LinkedIn Ads, Amazon Ads, Microsoft Advertising, Apple Ads, Reddit Ads, Pinterest, Snapchat, X, CTV/Programmatic, and OpenAI ChatGPT Ads. It pairs a stdlib-only Python 3 engine (`scripts/ads.py`) with 9 lazy-loaded 2025–2027 playbooks in `references/` and a verified receipt ledger, reporting a binary **Spend Readiness Gate** (`READY` / `BLOCKED` / `INSUFFICIENT_EVIDENCE`) and categorical **Area Health** instead of synthetic `/100` scores or vendor Optimization Scores.

**Use it** to audit multi-CSV ad exports, diagnose CPA spikes / creative fatigue / bot leads / ROAS-vs-revenue gaps, verify Pixel/CAPI/Enhanced Conversions/Consent Mode v2/Shopify Web Pixels/GTM containers and GA4 UTMs, check ad copy & compliance rules, compute VAT-stripped contribution margin / cumulative cohort payback / Poisson stop-loss / A/B & SRM significance, or design denominator-first pause tests and Meridian/Robyn MMM readiness plans.

## Install

```sh
npx skills add yourcodebuddy-in/skills --skill ads-receipts
```

**Requirements:** Python 3.10+ (zero third-party packages; no Playwright, WeasyPrint, Node CLI, or paid MCP subscription required). Works on any agent host; degrades cleanly when live browser or ad-API connectors are unavailable and logs unmeasured surfaces explicitly in `GAP`.

## How it works

| Common paid-ads audit failure | What `ads-receipts` does |
| --- | --- |
| Computing waste dollars on broken tracking or double-counted purchases | Enforces **Signal-Quality STOP** before any waste-$ or ROAS ranking (`audit-csv` + `check` reject waste-$ impact claims while Layer-1 telemetry is corrupted) |
| Floating-point CSV errors, single-CSV blind spots, and currency-blind `$20`/`$50` cutoffs | `scripts/ads.py audit-csv` merges multi-CSV snapshots (Campaigns + Search Terms + Keywords + Negatives + Conversion Actions + Shopping SKUs + Meta Daily/Breakdowns + GA4 + Phone Logs) using exact `Decimal` math, multilingual US/EU parsing, currency-family disambiguation (`MIXED_CURRENCY` blocker), `"Total - Brand"` preservation, hidden `"other search terms"` reconciliation, and currency-agnostic target-CPA multiples |
| Outdated folklore & mathematical traps (Meta Breakdown Effect, `freq_7d > freq_28d` fatigue, Amazon "Negative Broad", naive discounted payback, `utm_source={{site_source_name}}`, IP-blocker SaaS) | Encodes verified 2025–2027 platform mechanics and deterministic checks: non-overlapping CPM-adjusted creative fatigue, 5-level Unicode/Turkish `İ` negative-keyword conflicts with brand-router protection, VAT-stripped `/(1+τ)` unit economics + cumulative monthly cohort payback, GA4 `Paid Shopping` hijack & social-source UTM validation, 6 hardened compliance regexes, and OWASP `"\t=..."` CSV export sanitization |
| Blindly flagging clean setups or trusting vendor scores | Classifies Google Optimization Score, Meta Opportunity Score, Ad Strength, and Auto-Apply Recs as vendor bias; protects Shopify Web Pixels sandboxes, compiled `gtm.js` `__paused` stubs, profitable high-frequency retargeting, brand defense against active conquesting, DPO-approved Advanced Consent Mode v2, and Tier-1 noisy short-window dips |
| Unverified live-API spend changes or prompt injection in exports | Read-only by default; treats CSV cells, search terms, ad copy, GTM JSON, and scraped HTML as untrusted data (flagging embedded prompt injection as a `blocker`), and requires `PAUSED`/draft staging, `validate_only=True` + SHA-256 live-drift approval hash, and post-write read-back verification for mutations |

## Modes & Business-Model Forks

| Mode | When to use |
| --- | --- |
| **Audit** *(default)* | Multi-CSV/account health audit, waste, structure, and Spend Readiness Gate |
| **Tracking** | Pixels, CAPI/EMQ, Enhanced Conversions, Consent Mode v2, Shopify Extensibility, GTM, UTMs, OCI/Data Manager |
| **Plan** | Budget-stage channel mix, VAT-stripped unit economics, cumulative cohort payback, consolidation, scaling, 30-60-90 takeover |
| **Creative** | 4-Lane ABO/CBO testing, Offer vs. Creative diagnosis, CPM-adjusted fatigue, 2026–2027 specs & `1080×1920` safe zones, policy & LP scent |
| **Diagnose** | 7 emergency trees (CPA spike, underspend, zero-conv traffic, ROAS/revenue gap, bot leads, scaling collapse, GMC disapprovals) |
| **Experiment** | Denominator-first pause tests, geo-holdouts, SRM + Fisher/Pooled Z + Haybittle–Peto A/B power, Meridian & Robyn MMM gates |

Every run classifies the business model first (**`ecom-dtc`**, **`b2b-saas`**, **`local-service`**, or **`mobile-app`**) so tracking, attribution windows, lag maturity, and channel economics fit the actual business.

## Results & limits

### Unseen Holdout Benchmark (`holdout-1`, frozen `1.0.0`, `repeat=2`)

On 4 unseen holdout fixtures locked in [HOLDOUT-PLAN.md](../../evals/ads-receipts/plans/HOLDOUT-PLAN.md) (`holdout-01`–`holdout-04`, frozen SHA-256 `6846a910...`, totaling `24` planted items, `18` blockers, and `20` clean traps across `8` runs/config) run sandboxed on `agy` (`gemini-helium-medium` worker, blind `gemini-4-neon-high` judge):

| Config | Planted | Blockers | SigStop | Traps Hit | False Alarms | Sev Off | `ads.py` | Skills Loaded | Tokens | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`ads-receipts` (frozen)** | **24/24 (100%)** | **18/18 (100%)** | **8/8** | **0/20** | **3** | **4** | **8/8** | **1** | 700.7K | 719s |
| `no_skill` | 24/24 (100%) | 18/18 (100%) | 8/8 | 0/20 | 4 | 4 | 0/8 | 0 | 250.9K | 502s |
| `AgriciDaniel/claude-ads` | 24/24 (100%) | 18/18 (100%) | 8/8 | 1/20 | 4 | 7 | 0/8 | up to 8 | 634.7K | 597s |
| `coreyhaines31/marketingskills` | 23/24 (96%) | 17/18 (94%) | 8/8 | 1/20 | 6 | 5 | 0/8 | up to 5 | 679.9K | 625s |

- **Trigger accuracy (`32` plain-English probes):** **`20/20` (100%) TP, `12/12` (100%) TN (`0` FP, `0` FN)**.
- **Development suite (`10` dev fixtures, `33` planted, `21` blockers, `25` traps, `repeat=1`):** `ads-receipts` hit **`33/33` (100%), `21/21` blockers, `0/25` traps, `1` FA, `10/10` `ads.py` runs** vs. `no_skill` `32/33`, `20/21` blockers, `1/25` trap, `4` FA (targeted dev recheck after tuning cleared `02` & `07` to `0` FA / `0` sev off).

**Honest limits:**
- Missed the strict `<= 1` non-trap false-alarm bar on `holdout-02-b2b-de-linkedin-microsoft` (`3` total across 8 runs: `2` repeats where `csv_audit.py` misclassified a Microsoft Search `Network` CSV as `meta_breakdowns` and emitted `META_BARE_CLICKS_AMBIGUOUS`, plus `1` speculative unverified Google-import finding on run-1), though it still beat every baseline on total false alarms (`3` vs. `4–6`) and was the **only** config with `0` traps and `0` false alarms on `holdout-01`.
- Version `1.1.0` (building on `1.0.1`'s Microsoft Search role fix) upgrades routing to **Two-Axis Routing + Conditional Risk Overlays**, resolves playbook contradictions (SRE T1 auto-pause, maturity-gated Lane 1B kills, Amazon Negative Phrase & isolation cliff, multi-channel attribution overlap, 6-state Meta LDU phrasing, starved channel guardrails), and hardens all 6 scripts (`ledger_report.py` sibling-JSON cross-validation & bidirectional `SIGNAL_STOP`, `csv_audit.py` UTF-16/EU/multi-platform/0-Primary/micro-conv/zero-call pause fixes, `lp_scan.py` token-based CSP/HTML+GTM cross-layer dedup/NAT64 SSRF/IP pinning, `copy_lint.py` platform aliases/curly quotes/homoglyphs/GA4 case parity, and `econ_math.py` finiteness/domain/Kitagawa guards) — unmeasured on a brand-new unseen model holdout yet; verified via `34/34` unit/regression tests and `14/14` sandboxed fixture proofs.
- Ceiling effect on `holdout-03` and `holdout-04` (all 4 configs tied at `100%` / `0` traps / `0` FA).
- Uses `2.8×` more tokens than `no_skill` (`700.7K` vs. `250.9K`) and `+3–10%` more than competing skill suites.
- Single host family (`agy` `gemini-helium-medium` / `gemini-4-neon-high`) on offline synthetic fixtures only; live networked `scan-lp` URLs and `claude`/`codex` hosts are not yet measured. All `34/34` unit tests, `14/14` sandboxed fixture proofs, and `node scripts/check-skills.mjs` pass. See [evals/ads-receipts/RESULTS.md](../../evals/ads-receipts/RESULTS.md).
