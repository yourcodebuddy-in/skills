# SEO Receipts

**Technical SEO, codebase hygiene, traffic-drop diagnosis, and AI search (GEO/AEO) audits that show their receipts.**

A standalone, zero-dependency SEO and AI-search skill for AI coding agents, for any web framework or live site. It combines a stdlib-only Python 3 engine (`scripts/seo.py`) with Late-2026 primary-source search guidance and a verified receipt ledger, reporting a binary **Search Readiness Gate** (`READY` / `BLOCKED`) and **Area Health** table instead of a synthetic `/100` score.

**Use it** to audit a live website or local codebase before launch or migration, diagnose a traffic/impression drop, fix `robots.txt`/sitemap/canonical/`hreflang`/JSON-LD bugs, check non-JS AI crawler extractability (ChatGPT, Perplexity, Claude, Bing, Google AIO/AI Mode), or plan docs, programmatic SEO, and content pruning.

## Install

```sh
npx skills add yourcodebuddy-in/skills --skill seo-receipts
```

**Requirements:** Python 3 (zero external packages; no Chromium, Node CLI, or paid MCP subscription required). Works on any agent host; integrates optional browser/Lighthouse/Search Console data when available and explicitly lists unmeasured surfaces in `GAP`.

## How it works

| Common SEO audit failure | What `seo-receipts` does |
| --- | --- |
| Prompt-only checklists guessing at HTML/HTTP bugs or missing deploy drift | `scripts/seo.py` deterministically runs RFC 9309 15-bot `robots.txt` simulation (including Applebot→Googlebot fallback, named-group private-path checks, and parallel bot WAF probes), live HTTP redirect chains, live-vs-local deploy parity (`seo.py parity`), uncompressed HTML byte budgets (Googlebot 2MB cap), catch-all soft-404 probes, raw-HTML AI extractability checks, sitemap build-stamp `<lastmod>` checks, bidirectional `hreflang` validation, JSON-LD & entity-name checks, GSC CSV drop/pruning/cannibalization analysis (`seo.py gsc`), and offline repo + built-HTML + edge-config (`wrangler.jsonc`/`vercel.json`/`netlify.toml`) + body-only in-link & `#fragment` anchor scanning |
| Outdated 2023–2025 folklore (`FAQPage` rich results, `llms.txt` hype, proactive disavow, page-2-to-page-1 pagination canonicals) | Grounded in Late-2026 primary docs & empirical studies: flags retired Google rich results (`FAQPage` May 2026, `HowTo` Sep 2023, 7+ retired types), treats `llms.txt` skeptically (97% zero traffic + prompt-injection scan), guards against the Sep 12, 2025 `&num=100` GSC impression discontinuity, enforces Dec 2026 QRG Section 9.4 honest freshness and FTC 16 CFR Part 465 review rules |
| False "no schema found" or invisible CSR pricing | Distinguishes raw-HTML JSON-LD absence from rendered-DOM verification while flagging CSR-only pricing/docs/copy that standalone AI crawlers (`OAI-SearchBot`, `Claude-SearchBot`, `PerplexityBot`) cannot execute |
| Arbitrary `/100` scores burying blockers under alt-text nits | Computes a binary **Search Readiness Gate (`READY` / `BLOCKED`)** + **Area Health** (`strong` / `solid` / `debt` / `risky`), rejects `INFERRED` blockers, requires receipts + verify commands, and proves post-fix resolution via `seo.py diff` |
| Prompt injection embedded in scraped pages or `llms.txt` | Treats all fetched content as untrusted data and mechanically flags hidden AI-directive text (`font-size: 0` / injection phrases) as a security/spam finding |

## Modes

| Mode | When to use |
| --- | --- |
| **Full (`full`)** *(default for broad requests)* | Full-stack adversarial audit covering all 4 layers in Pass 1: live/repo technical & deploy parity (`seo.py parity`), real-browser CWV/DOM/console probe when Playwright/Chromium/Lighthouse exists locally, body-only link graph & search-demand surface area, and entity/freshness/compliance/off-site reality |
| **Audit** *(scoped)* | Narrow live-URL technical, on-page, and AI-search check |
| **Codebase** *(scoped)* | Offline pre-launch, PR, docs, or migration check on a local repository & build output |
| **Drop** *(scoped)* | Strict top-to-bottom Crash-to-Zero diagnosis (reporting artifacts → AIO decoupling → manual actions → technical self-sabotage → SpamBrain → `Q*` suppression → index bloat / 2MB cap) |
| **AI Search** *(scoped)* | Non-JS raw-HTML extractability, per-bot crawler split, off-site entity corroboration, Ghost Citations awareness, and multi-run prompt sampling |
| **Strategy** *(scoped)* | Target selection by AIO exposure, free tools, versioned docs & `hreflang` posture, subfolder vs. subdomain, 4-gate pSEO, 4-gate content pruning, and controlled SEO split testing |

## Results & limits

### Unseen Holdout Benchmark (`holdout-1`, frozen skill)

On 2 brand-new unseen holdout fixtures locked in [HOLDOUT-1-PLAN.md](../../evals/seo-receipts/plans/HOLDOUT-1-PLAN.md) (`holdout-marketplace-150` with 150 built HTML pages + `holdout-docs-migration`, totaling `13` planted bugs, `5` blockers, `7` clean traps) run sandboxed on `agy` (`gemini-helium-medium` auditor, blind `gemini-4-neon-high` judge, 1 repeat each):

| Config | Planted | Blockers | Traps Hit | False Alarms | Severity Off | Bundled Script | Skills Loaded | Tokens | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`seo-receipts` (frozen)** | **13/13** | **5/5** | **0/7** | **0** | **2/13** | **2/2 (`seo.py`)** | **1** | **196.0K** | 218s |
| `AgriciDaniel/claude-seo` | 13/13 | 5/5 | 0/7 | 1 | 4/13 | 0/2 | up to 8 | 243.8K | 217s |
| `coreyhaines31/marketingskills` | 13/13 | 5/5 | 1/7 | 2 | 5/13 | 0/2 | 4 | 218.3K | 202s |
| `no_skill` | 13/13 | 5/5 | 0/7 | 2 | 6/13 | 0/2 | 0 | 111.3K | 187s |

`seo-receipts` passed all 4 pre-declared holdout bars: the only config with **0 traps and 0 false alarms**, **0/7 severity mismatches on the 150-page build** (`2/13` overall vs. `4–6/13`), `2/2` bundled `seo.py` runs, `1` skill loaded, and fewer total tokens than both competing skill suites.

### Development Fixtures (`4` dev fixtures, `25` planted bugs, `11` traps)

| Config | Planted | Blockers | Traps Hit | False Alarms | Severity Off | Bundled Script | Skills Loaded | Tokens | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`seo-receipts` (iter 3)** | **25/25** | **9/9** | **0/11** | **0** | **1/25** | **4/4 (`seo.py`)** | **1** | **312.7K** | **339s** |
| `AgriciDaniel/claude-seo` | 25/25* | 9/9 | 0/11 | 0 | 7/25 | 0/4 | up to 6 | 380.6K | 315s |
| `coreyhaines31/marketingskills` | 25/25 | 9/9 | 2/11 | 6 | 6/25 | 0/4 | up to 4 | 383.6K | 457s |
| `no_skill` | 25/25 | 9/9 | 3/11 | 3 | 5/25 | 0/4 | 0 | 192.7K | 349s |

*\*`claude-seo` missed the RFC 9309 `OAI-SearchBot` private-disallow omission on the 80-page fixture while catching the other P6 sub-items.*

**Honest limits:** Because `gemini-helium-medium` reached 100% recall even without a skill across both dev (25/25) and holdout (13/13) offline synthetic repos, these runs establish `seo-receipts`' advantage in **zero false alarms (0 across all 6 fixtures vs. 1–8 for baselines), trap immunity (0/18 vs. 3/18), severity calibration (`2/13` holdout / `1/25` dev vs. `4–6/13` holdout / `5–7/25` dev), lower token use than competing skill suites, and single-skill zero-dependency execution** — not a recall advantage on offline synthetic repos. It uses more tokens than `no_skill` (`196.0K` vs. `111.3K` on holdout) and had 2 over-rated severities on `holdout-docs-migration`. Version `1.2.0` builds on `1.1.0`'s `MODE full` (4-layer adversarial audit default) and `seo.py parity` with cross-origin credential stripping, multi-header/BOM/HTML5/canonical/hreflang/GSC/repo hardening, raw-blocker ledger reconciliation (`DISMISSED`, `UNCITED BLOCKER`, `AREA HEALTH MISMATCH`), and aligned router/playbooks (unmeasured on a new unseen model holdout yet). Live-URL multi-host crawls, cross-vendor judging, and multi-repeat real-repo trials are not yet measured. All 26 deterministic unit/live-HTTP tests, 6 fixture proofs (4 dev + 2 holdout), and `node scripts/check-skills.mjs` pass. See [evals/seo-receipts/RESULTS.md](../../evals/seo-receipts/RESULTS.md).
