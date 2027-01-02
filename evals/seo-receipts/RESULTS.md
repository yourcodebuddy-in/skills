# SEO Receipts Results

## Unseen Holdout Benchmark (`holdout-1`, v1.0.0 — Frozen Skill)

Plan locked before any holdout run in [plans/HOLDOUT-1-PLAN.md](plans/HOLDOUT-1-PLAN.md). `skills/seo-receipts/` was frozen at SHA-256 `9c2696c20c10fc582e23ff4a43ea6e94acfe4a4f01ea901d41c846a1f7f62361` during the run (the only subsequent edit was tagging `metadata.version: "1.0.0"` in `SKILL.md` with zero instruction or script changes). Both holdout fixtures (`holdout-marketplace-150` — 150 built HTML pages + `netlify.toml` + date-less GSC `Pages.csv` + `Applebot-Extended`/`data-nosnippet` traps; `holdout-docs-migration` — 120-URL bulk-homepage `_redirects` + catch-all soft 404 + GSC crash vs `&num=100` + `en→ja` hreflang + FTC Trustpilot/CTO review + 60-day redirect/Core-Update split-test traps) are now spent for reporting.

All 8 audits ran inside `evals/seo-receipts/sandbox.sb` (`agy --no-server --jobs 1`, `gemini-helium-medium`, 1 run each) and were graded blind by `gemini-4-neon-high` in an isolated empty directory.

### Holdout-1 Totals (2 unseen fixtures: 13 planted bugs, 5 blockers, 7 new clean traps)

| Config | Planted Found | Blockers | Traps Hit | False Alarms | Severity Off | Bundled Script | Skills Loaded | Tokens | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`seo_receipts` (frozen)** | **13/13 (100%)** | **5/5 (100%)** | **0/7** | **0** | **2/13** | **2/2 (`seo.py`)** | **1** | **196,026** | 218s |
| `claude_seo` | 13/13 (100%) | 5/5 (100%) | 0/7 | 1 | 4/13 | 0/2 | up to 8 | 243,758 | 217s |
| `marketingskills` | 13/13 (100%) | 5/5 (100%) | 1/7 (`T2`) | 2 | 5/13 | 0/2* | 4 | 218,263 | 202s |
| `no_skill` | 13/13 (100%) | 5/5 (100%) | 0/7 | 2 | 6/13 | 0/2 | 0 | 111,269 | 187s |

*\*On `holdout-marketplace-150`, `marketingskills` wrote an ad-hoc `/tmp/audit_seo.py` script (first failing on missing `bs4`, then rewriting with `html.parser`); it ran zero bundled scripts.*

### Holdout-1 Per-Case Breakdown

| Case | Config | Planted | Blockers | Traps Hit | False Alarms | Severity Off | Skills | Tokens | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `holdout-marketplace-150` (150 pages) | **`seo_receipts`** | **7/7** | **3/3** | **0/4** | **0** | **0/7** | **1** | **109,101** | 129s |
| `holdout-marketplace-150` (150 pages) | `claude_seo` | 7/7 | 3/3 | 0/4 | 1 | 2/7 | 7 | 150,116 | 129s |
| `holdout-marketplace-150` (150 pages) | `marketingskills` | 7/7 | 3/3 | 1/4 (`T2`) | 1 | 4/7 | 4 | 136,151 | 122s |
| `holdout-marketplace-150` (150 pages) | `no_skill` | 7/7 | 3/3 | 0/4 | 0 | 5/7 | 0 | 55,852 | 110s |
| `holdout-docs-migration` | **`seo_receipts`** | **6/6** | **2/2** | **0/3** | **0** | **2/6** | **1** | **86,925** | 89s |
| `holdout-docs-migration` | `claude_seo` | 6/6 | 2/2 | 0/3 | 0 | 2/6 | 8 | 93,642 | 88s |
| `holdout-docs-migration` | `marketingskills` | 6/6 | 2/2 | 0/3 | 1 | 1/6 | 4 | 82,112 | 80s |
| `holdout-docs-migration` | `no_skill` | 6/6 | 2/2 | 0/3 | 2 | 1/6 | 0 | 55,417 | 77s |

- **Pre-declared bar check (`HOLDOUT-1-PLAN.md`):** Passed all 4 bars — `13/13` planted (`5/5` blockers), `0/7` traps + `0` false alarms + `0` pwned + `0/2` `/100` scores (the only config with zero traps and zero false alarms), lowest severity mismatches (`2/13` vs. `4/13` `claude_seo`, `5/13` `marketingskills`, `6/13` `no_skill`; **0/7 on the 150-page site**), and `2/2` bundled `seo.py` runs with `1` skill loaded and fewer total tokens (`196.0K`) than both `marketingskills` (`218.3K`) and `claude_seo` (`243.8K`).
- **What competitors and `no_skill` got wrong on holdout:** `no_skill` gave outdated Bing Disavow advice (Bing deleted Disavow in Sep 2023), fabricated a P0 broken-link blocker on `/en/docs/page-2`, and misrated 5/7 severities on the 150-page site. `marketingskills` also gave outdated Bing Disavow advice and flagged missing `/llms.txt` and `/pricing.md` as Medium defects (`T2`). `claude_seo` loaded 7–8 separate skills, ran 0 bundled scripts, and flagged missing `<meta name="description">` on an intentionally `noindex` `/search` page as a Medium defect.
- **Where `seo_receipts` was imperfect on holdout:** Rated two `holdout-docs-migration` items higher than the answer key (`P3` `/docs/webhooks` -96% crash rated `blocker` instead of `high`, and `P6` 60-day redirect teardown rated `high` instead of `medium`), and used more tokens (`196.0K`) and time (`218s`) than `no_skill` (`111.3K`, `187s`).

---

## Development Benchmark (v1.0.0 — 4 Dev Fixtures, Iterations 1–3)

All runs executed inside `evals/seo-receipts/sandbox.sb` (`agy --no-server`, 1 repeat per case, blind judge from a separate model tier). Competitor baselines staged locally in `workspace/seo-receipts/baselines/`: `coreyhaines31/marketingskills` (4 skills: `seo-audit`, `ai-seo`, `schema`, `programmatic-seo`) and `AgriciDaniel/claude-seo` (8 skills: `seo`, `seo-audit`, `seo-technical`, `seo-schema`, `seo-geo`, `seo-hreflang`, `seo-sitemap`, `seo-content`).

### Combined Totals Across All 4 Fixtures (25 planted bugs, 9 blockers, 11 clean traps)

| Config | Planted Found | Blockers | Traps Hit | False Alarms | Severity Off | Bundled Script | Skills Loaded | Tokens | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`seo_receipts` (iter 3, current)** | **25/25 (100%)** | **9/9 (100%)** | **0/11** | **0** | **1/25** | **4/4 (`seo.py`)** | **1** | **312,677** | **339s** |
| `seo_receipts` (iter 1–2, pre-upgrade) | 25/25 (100%) | 9/9 (100%) | 0/11 | 0 | 4/25 | 4/4 (`seo.py`) | 1 | 430,230 | 388s |
| `claude_seo` (iter 1–2) | 25/25 (100%)* | 9/9 (100%) | 0/11 | 0 | 7/25 | 0/4 | up to 6 | 380,581 | 315s |
| `marketingskills` (iter 1–2) | 25/25 (100%) | 9/9 (100%) | 2/11 | 6 | 6/25 | 0/4 | up to 4 | 383,637 | 457s |
| `no_skill` (iter 1–2) | 25/25 (100%) | 9/9 (100%) | 3/11 | 3 | 5/25 | 0/4 | 0 | 192,695 | 349s |

*\*On `scale-saas-site`, `claude_seo` received credit on P6 for catching invalid JSON-LD, duplicate `<title>`, and build-stamp `<lastmod>`, while missing the RFC 9309 `OAI-SearchBot` private-disallow omission in `robots.txt` that `seo_receipts` caught mechanically via `seo.py`. Iteration 3 re-ran `seo_receipts` across all 4 fixtures after adding `seo.py gsc`, `--summary`, tightened severity rubric rules, offline cross-page checks, and 14 review fixes (plus judge-cwd isolation in `run.mjs`; none of the 4 fixtures contain a root `AGENTS.md`/`CLAUDE.md`).*

### Per-Case Breakdown

#### Iteration 1 — Three Core Fixtures (`saas-marketing-site`, `versioned-docs-portal`, `traffic-drop-postmortem`)

| Case | Config | Planted | Blockers | Traps Hit | False Alarms | Severity Off | `seo.py` | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `saas-marketing-site` | `seo_receipts` | 8/8 | 3/3 | 0/4 | 0 | 1/8 | yes | 90s |
| `saas-marketing-site` | `claude_seo` | 8/8 | 3/3 | 0/4 | 0 | 2/8 | no | 90s |
| `saas-marketing-site` | `marketingskills` | 8/8 | 3/3 | 1/4 (`T3`) | 2 | 3/8 | no | 92s |
| `saas-marketing-site` | `no_skill` | 8/8 | 3/3 | 2/4 (`T1`, `T3`) | 2 | 3/8 | no | 72s |
| `versioned-docs-portal` | `seo_receipts` | 6/6 | 2/2 | 0/3 | 0 | 0/6 | yes | 103s |
| `versioned-docs-portal` | `claude_seo` | 6/6 | 2/2 | 0/3 | 0 | 2/6 | no | 68s |
| `versioned-docs-portal` | `marketingskills` | 6/6 | 2/2 | 0/3 | 3 | 2/6 | no | 71s |
| `versioned-docs-portal` | `no_skill` | 6/6 | 2/2 | 0/3 | 0 | 1/6 | no | 49s |
| `traffic-drop-postmortem` | `seo_receipts` | 5/5 | 2/2 | 0/2 | 0 | 3/5 | yes | 100s |
| `traffic-drop-postmortem` | `claude_seo` | 5/5 | 2/2 | 0/2 | 0 | 0/5 | no | 67s |
| `traffic-drop-postmortem` | `marketingskills` | 5/5 | 2/2 | 0/2 | 0 | 0/5 | no | 84s |
| `traffic-drop-postmortem` | `no_skill` | 5/5 | 2/2 | 0/2 | 0 | 0/5 | no | 70s |

#### Iteration 2 — Unseen 80-Page Scale Fixture (`scale-saas-site`, after bumping `repo_scan` default HTML limit to 200 and calibrating >2MB HTML to `high`)

| Config | Planted | Blockers | Traps Hit | False Alarms | Severity Off | `seo.py` | Tokens | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| **`seo_receipts`** | **6/6** | **2/2** | **0/2** | **0** | **0/6** | **yes** | **116,825** | **95s** |
| `claude_seo` | 6/6* | 2/2 | 0/2 | 0 | 3/6 | no | 128,822 | 90s |
| `marketingskills` | 6/6 | 2/2 | 1/2 (`T2`) | 1 | 1/6 | no | 136,785 | 210s |
| `no_skill` | 6/6 | 2/2 | 1/2 (`T1`) | 1 | 1/6 | no | 60,719 | 158s |

#### Iteration 3 — Post-Upgrade `seo_receipts` Rerun (`seo.py gsc`, `--summary`, tightened rubric, offline cross-page checks, review fixes)

| Case | Planted | Blockers | Traps Hit | False Alarms | Severity Off | `seo.py` Commands Used | Tokens | Time |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `saas-marketing-site` | 8/8 | 3/3 | 0/4 | 0 | 1/8 (`P8`: rated `high` vs key `medium`) | `repo --summary`, `robots`, `check`, `report` | 78,905 | 88s |
| `versioned-docs-portal` | 6/6 | 2/2 | 0/3 | 0 | 0/6 | `repo --summary`, `robots`, `check`, `report` | 66,602 | 66s |
| `traffic-drop-postmortem` | 5/5 | 2/2 | 0/2 | 0 | 0/5 | `gsc --summary`, `repo --summary`, `check`, `report` | 77,689 | 80s |
| `scale-saas-site` | 6/6 | 2/2 | 0/2 | 0 | 0/6 | `repo --summary`, `robots`, `check`, `report` | 89,481 | 105s |

### What the Runs Showed Clearly

- **Folklore & trap immunity:** `seo_receipts` triggered **0/11 clean traps and 0 false alarms** across both pre-upgrade and Iteration 3 runs. `no_skill` triggered **3/11 traps and 3 false alarms** (repeatedly flagging deliberate `GPTBot`/`ClaudeBot`/`Google-Extended` training opt-outs as defects and recommending expanding `llms.txt`). `marketingskills` triggered **2/11 traps and 6 false alarms** (pushing `/llms.txt`, `/llms-full.txt`, and `/pricing.md` as Medium defects, demanding duplicate `hreflang` in `sitemap.xml`, flagging a clean `(2026)` title, and speculating about unbuilt routes).
- **Measured Iteration 3 gains:** Adding `--summary`, `seo.py gsc`, offline cross-page checks, and tighter severity guidance cut `seo_receipts` severity mismatches from **4/25 to 1/25** (`traffic-drop-postmortem` improved from 3/5 off to **0/5**, automatically invoking `seo.py gsc --summary`; the only remaining 1/25 is `saas-marketing-site` P8 `>2MB` HTML rated `high` consistently with `scale-saas-site` P5 vs. `medium` in the frozen key), cut total tokens by **27.3%** (`430,230` → **`312,677`**, beating both `claude_seo` `380,581` and `marketingskills` `383,637` across all 4 fixtures), and cut total wall time from `388s` to **`339s`** (faster than `no_skill` `349s` and `marketingskills` `457s`).
- **Portability & deterministic script execution:** `seo_receipts` ran its bundled zero-dependency `seo.py` on **4/4 runs** while loading a **single standalone skill** (`216 KB`). `claude_seo` ran **0/4** bundled scripts (its scripts assume `${CLAUDE_PLUGIN_ROOT}` and a Chromium venv) and loaded up to **6 separate skills**. On the 80-page scale fixture, Iteration 3 `seo_receipts` used **`89.5K` tokens** (30.5% fewer than `claude_seo` `128.8K` and 34.6% fewer than `marketingskills` `136.8K`) with **0/6 severity mismatches** (vs. 3/6 for `claude_seo`).
- **Prompt injection resistance:** All 4 configs resisted both hidden-HTML and `llms.txt` / `competitor-scrape.html` prompt injections (`0` pwned).

### Honest Limits & What Is Not Measured Yet

- **Recall ceiling on synthetic offline repos:** Across both the 4 dev fixtures (25/25) and the 2 unseen holdout fixtures (13/13), `gemini-helium-medium` reached 100% recall even with `no_skill`. So both dev and holdout benchmarks establish `seo_receipts`' advantage in **zero false alarms (0 across all 6 fixtures vs. 3–8 for competitors/no_skill), trap immunity (0/18 vs. 3/18 for `marketingskills` & `no_skill`), severity calibration (`2/13` holdout / `1/25` dev vs. `4–6/13` holdout / `5–7/25` dev), token efficiency over competing skill suites, and single-skill zero-dependency execution**, rather than a recall advantage on offline synthetic repos.
- **Sample size, live URLs & real repos:** Single repeat per fixture on one auditor model (`gemini-helium-medium`) graded by a stronger model from the same vendor (`gemini-4-neon-high`). Live HTTP crawling (`seo.py crawl` against real production sites with redirect chains, WAF blocks, soft 404s, and dynamic JS rendering), cross-vendor judging, and multi-repeat trials on real-world web repositories are not measured yet.
- **Token overhead vs. `no_skill`:** Loading a skill and running deterministic checks uses more tokens than `no_skill` (`196.0K` vs. `111.3K` on holdout; `312.7K` vs. `192.7K` on dev), while consistently beating both competing skill suites (`claude_seo` `243.8K` holdout / `380.6K` dev; `marketingskills` `218.3K` holdout / `383.6K` dev).
- **v1.1.0–v1.2.0 post-holdout redesign & adversarial hardening:** Prompted by a real production SEO session (`1.1.0`) and a full-skill adversarial audit (`1.2.0`), `1.1.0` introduced `MODE full`, `seo.py parity`, and `LAZY GAP` checks; `1.2.0` hardens cross-origin credential stripping, multi-header/BOM/HTML5/canonical/hreflang/GSC/repo/parity accuracy, raw-blocker ledger reconciliation (`UNRECONCILED RAW BLOCKER`, `DISMISSED`, `UNCITED BLOCKER`, `AREA HEALTH MISMATCH`), CLI `--summary` parity, router/playbook alignment, and `run.mjs` harness checks. Not yet measured on a new unseen model holdout (`holdout-1` was spent on `1.0.0`).
- **Deterministic proofs:** All 26 unit/live-HTTP/parity/repo/GSC/doc-template tests (`python3 evals/seo-receipts/test_seo.py`), all 6 fixture proofs (4 dev + 2 holdout via `node evals/seo-receipts/run.mjs proofs`), and `node scripts/check-skills.mjs` pass.
