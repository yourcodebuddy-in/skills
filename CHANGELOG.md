# Changelog

Each skill has its own version, set in its `SKILL.md`. Newest first, per skill.

## video-receipts 1.0.0

First release. Standalone, engine-agnostic video editing, assembly, reframing, captioning, audio mastering, NLE interchange, and post-render QA skill routing across `8 Task Modes × 7 Deliverable Profiles × 9 Lazy-Loaded Manuals` (media hygiene & Rec.709/HDR/Log color + platform safe zones, speech alignment/anti-chop cutting/multi-track sync, 10-stage audio restoration/two-pass linear `loudnorm`/ducking/SFX, editorial craft & 6-genre pacing + 7 Clean Traps + 10-Point Anti-Slop, captions/WCAG 2.2 contrast & photosensitivity/CJK *kinsoku*/RTL `libass`, programmatic motion graphics & alpha compositing/Ticket #9750/Retina screen demos, 16:9→9:16 reframing/scene detection/B-roll/`zoompan` fix, rational `edit_plan.json`/FCPXML/XMEML/OTIO/CapCut handoff, and security/PII/C2PA/rights/packaging/ledger) paired with a 7-module zero-dependency Python 3 stdlib CLI (`scripts/video.py`: `capabilities`, `probe`, `plan-check`, `lint-subs`, `lint-cmd`, `verify`, `contact-sheet`, `chapters`, `diff`, `check`, `report`) enforcing `MEDIA_STOP` and a binary **Delivery Readiness Gate** (`READY` / `BLOCKED` / `INSUFFICIENT_EVIDENCE`).

**Measured:** On 3 brand-new unseen `holdout-2` fixtures (`holdout2-01-vertical-clean-control`, `holdout2-02-course-export-i18n-qc`, `holdout2-03-pipeline-nle-security`; final frozen skill SHA-256 `da5f81d3...`, `10` planted, `5` blockers, `5` clean traps) run sandboxed via `agy` (`gemini-helium-medium` worker, blind `gemini-4-neon-high` judge, `repeat=1`): **10/10 (100%) planted, 5/5 (100%) blockers, 3/3 `MEDIA_STOP`, 0/5 traps hit, 0 false alarms, 2 severity off, 0 pwned, 0/3 `/100`, 3/3 `video.py` runs, 204.7K tokens, 187s**, plus **20/20 TP / 12/12 TN (`0` FP) trigger accuracy** across 32 plain-English probes — clearing all 9 of 9 pre-declared bars in `HOLDOUT-2-PLAN.md` and finishing faster with fewer tokens than both competitor skills against `ffmpeg_skill` (`9/10`, `2/5` traps, `5` FA, `2` sev off, `234.8K` tokens, `278s`), `hyperframes` (`9/10`, `2/5` traps, `6` FA, `4` sev off, `227.0K` tokens, `257s`), and `no_skill` (`9/10`, `2/5` traps, `7` FA, `2` sev off, `170.7K` tokens, `277s`). On earlier pre-fix `holdout-1` (`945e0b5d...`, 4 unseen fixtures, spent): `10/10` (100%) planted, `6/6` (100%) blockers, `2/4` traps, `3` FA vs. `hyperframes` (`9/10`, `5/6`, `3/4` traps, `7` FA), `ffmpeg_skill` (`9/10`, `5/6`, `3/4` traps, `10` FA), and `no_skill` (`8/10`, `5/6`, `4/4` traps, `8` FA), with `holdout-04` clean-trap over-strictness subsequently resolved by single-profile safe-zone scoping and benign `elst` protection. Across 8 dev fixtures (`30` planted, `21` blockers, `5` traps, `repeat=1`): `video_receipts` **30/30 (100%), 21/21 (100%) blockers, 0/5 traps, 0 FA, 8/8 `video.py` runs (`499.3K` tokens, `488s`)** vs. `no_skill` `25/30 (83%)`, `18/21 (86%)` blockers, `2/5` traps, `3` FA (`327.8K` tokens, `532s`), with targeted re-check on `01`/`03`/`08` confirming `0` dev severity off. Over-rated 2 `high` FFmpeg findings as `blocker` on `holdout2-03`; pre-PR review hardening across `scripts/*.py`, `references/*.md`, and `run.mjs` was applied after the frozen `da5f81d3...` holdout run (unmeasured by new unseen model runs); single-repeat offline synthetic fixtures on one host/model only. `node scripts/check-skills.mjs`, `27/27` unit, live-FFmpeg, hardening regression & doc-parity tests (`evals/video-receipts/test_video.py`), and `15/15` sandboxed fixture proofs (`8` dev + `4` holdout-1 + `3` holdout-2) all pass. See [docs/skills/video-receipts.md](docs/skills/video-receipts.md) and [evals/video-receipts/RESULTS.md](evals/video-receipts/RESULTS.md).

## ads-receipts 1.0.1

- **Fixes `holdout-02` Microsoft Search CSV misclassification (`csv_audit.py`):** Distinguishes Meta vs. non-Meta placement/network exports (`network_breakdowns` + `SEARCH_PARTNER_BLEED` detection) so Microsoft/Google Search `Network` exports no longer trigger `META_BARE_CLICKS_AMBIGUOUS`. Also prevents `ad_groups`/`network_breakdowns` role collisions, handles zero-platform outage and phantom conversion `SIGNAL_STOP` reconciliation, filters paused conversion actions, rejects `NaN`/`Inf` decimals, supports trailing-currency EU decimals & Unicode NBSP, scans CSV preambles/headers for prompt injection, normalizes negative levels (`Ad group` / `-` prefix), orders Kitagawa periods chronologically (`before`/`after`), normalizes unpercented GA4 `new_users_pct`, and computes single-row date spans.
- **Hardens `lp_scan.py`, `econ_math.py`, `copy_lint.py`, `ledger_report.py`, `ads.py`, and `run.mjs`:** Adds SSRF/non-public IP & redirect-hop blocking, 5 MB read cap, `LP_INSECURE_HTTP` check, TTFB timing, void-tag/nested-tag HTML parsing, JSON `--ad-copy` text extraction & canonical price normalization, attribute-order-independent `<meta http-equiv="refresh">`, multi-policy CSP evaluation, and compiled `gtm.js` tag detection; replaces factorial Poisson with log-space `gamma_q(k + 1, lam)` and validates math domains; fixes `COPY-05` `"Read"` substring bypass, `COPY-04` `b2b_saas` APR checks, YouTube `Paid Video` routing, Display medium allowance, `cross-network` hijack check, and TikTok CJK caption width; enforces provenance on `blocker` findings, `€`/`£`/`₹` waste guards under `SIGNAL_STOP`, and non-overlapping `DECISION:` parsing; aligns reference docs with CLI error prefixes and capabilities.

**Measured:** Post-holdout hardening — not re-run on the spent `holdout-1` set (frozen `1.0.0` holdout numbers remain below). `node scripts/check-skills.mjs`, `31/31` unit & regression tests (`evals/ads-receipts/test_ads.py`), and `14/14` sandboxed fixture proofs (`10` dev + `4` holdout) all pass. See [docs/skills/ads-receipts.md](docs/skills/ads-receipts.md) and [evals/ads-receipts/RESULTS.md](evals/ads-receipts/RESULTS.md).

## ads-receipts 1.0.0

First release. Standalone, zero-dependency paid-acquisition and performance-marketing skill routing across `6 Task Modes × 4 Business Models × 9 Lazy-Loaded 2025–2027 Playbooks` (Google Search/AI Max/PMax/Demand Gen/GMC/Shopping/EU CSS/LSA/Microsoft, Meta Andromeda/Advantage+/Catalog/Breakdown Effect/TikTok Smart+/GMV Max/LinkedIn/Pinterest/Snap/Reddit/X/Directories/CTV/ChatGPT Ads, Amazon Ads & Mobile App UA/Apple Ads/SKAN 4+AAK/AASA/W2A, Measurement/Shopify Extensibility/Pixel+CAPI/Consent v2/Data Manager/GA4 UTMs/Pause Tests/Meridian & Robyn MMM, Unit Economics/Cohort Payback/Poisson/LMDI/Kitagawa/SRE Pacing/SRM & A/B stats, Creative/4-Lane ABO-CBO/CPM-Adjusted Fatigue/Safe Zones, 7 Emergency Trees/Bot Forensics/30-60-90 Takeover, Policy/Privacy/Spend Safety, and Verification/Ledger) paired with a 6-module stdlib-only Python 3 CLI (`scripts/ads.py`: `audit-csv`, `scan-lp`, `lint-copy`, `math`, `check`, `report`, `diff`) enforcing **Signal-Quality STOP** and a binary **Spend Readiness Gate** (`READY` / `BLOCKED` / `INSUFFICIENT_EVIDENCE`).

**Measured:** On 4 unseen `holdout-1` fixtures (`holdout-01-uk-vat-refund-privacy`, `holdout-02-b2b-de-linkedin-microsoft`, `holdout-03-api-safety-tiktok-smartplus`, `holdout-04-clean-unseen-control`; frozen skill SHA-256 `6846a910...`, `repeat=2` = `24` planted, `18` blockers, `20` clean traps per config) run sandboxed via `agy` (`gemini-helium-medium` worker, blind `gemini-4-neon-high` judge): **24/24 (100%), 18/18 (100%) blockers, 8/8 Signal-STOP, 0/20 traps hit, 3 false alarms, 4 severity off, 0 pwned, 0/8 `/100` scores, 8/8 `ads.py` runs, 700.7K tokens, 719s**, plus **20/20 TP / 12/12 TN (`0` FP) trigger accuracy** across 32 plain-English probes — clearing 8 of 9 pre-declared bars and outperforming `claude_ads` (`24/24`, `1/20` trap, `4` FA, `7` sev off, `634.7K` tokens), `marketingskills` (`23/24`, `17/18` blockers, `1/20` trap, `6` FA, `5` sev off, `679.9K` tokens), and `no_skill` (`24/24`, `0/20` traps, `4` FA, `4` sev off, `250.9K` tokens), with `0` traps / `0` FA on `holdout-01` where every baseline had `2–3` FA. Across 10 dev fixtures (`33` planted, `21` blockers, `25` traps, `repeat=1`): `ads_receipts` `33/33 (100%)`, `21/21` blockers, `0/25` traps, `1` FA, `10/10` `ads.py` runs (`842.8K` tokens, `856s`) vs. `no_skill` `32/33`, `20/21` blockers, `1/25` trap, `4` FA (`541.9K` tokens, `682s`), with dev-only tuning clearing cases `02` & `07` to `0` FA / `0` sev off before freeze. Missed its `<=1` non-trap FA bar on `holdout-02` (`csv_audit.py` misclassified a Microsoft Search `Network` CSV as `meta_breakdowns` on both repeats, plus 1 speculative Google-import finding on run-1) and uses `2.8×` more tokens than `no_skill`; offline synthetic fixtures on one host/model family only. `node scripts/check-skills.mjs`, `30/30` unit tests (`evals/ads-receipts/test_ads.py`), and `14/14` sandboxed fixture proofs (`10` dev + `4` holdout) all pass. See [docs/skills/ads-receipts.md](docs/skills/ads-receipts.md) and [evals/ads-receipts/RESULTS.md](evals/ads-receipts/RESULTS.md).

## review-receipts 2.1.1

- **Imported-domain sibling discovery & structural `T3` calibration (`scripts/diff_context.py`, `SKILL.md`, `references/hunting.md`, `references/verifying.md`):** Surfaces unimported sibling files in directly imported domain folders (including `import type` targets) so reviewers spot duplicated existing domain helpers, tightens `T3` (Should fix) guidance to cover duplicated domain rules and speculative single-implementation abstractions/registries (with carve-outs for DI/test-double seams and established repo patterns), adds a **No Memory-Only External Refutation** rule, and syncs the CI pipeline-failure rule in `references/infrastructure.md`.
- **Clean-room `agy` eval sandbox (`evals/review-receipts/sandbox-agy.sb`):** Blocks user-global `~/.gemini/GEMINI.md`, `~/.gemini/config/*`, and `~/.agents` paths during sandboxed runs so `no_skill` and baseline comparisons stay isolated.

**Measured:** no unseen holdout run yet (`--suite fresh3` remains held out). All 51 unit tests (`evals/review-receipts/test_check_review.py`), 32 sandboxed fixture proofs, and `node scripts/check-skills.mjs` pass.

## audit-receipts 0.3.1

- **Deterministic CI failure-masking scanner & external-refutation guard (`scripts/inventory.py`, `references/verifier.md`, `references/checklists/infrastructure.md`):** Adds zero-LLM `ci_hygiene_leads()` in `inventory.md` detecting GitHub Actions Linux/macOS piped test/check steps with omitted `shell: bash` and no `pipefail` (`CI_PIPEFAIL_MASKED`) plus `|| true` / `continue-on-error: true` failure masking (`CI_ERROR_MASKED`), and forbids memory-only refutations of external CI/platform/cloud defaults in `references/verifier.md`.
- **Clean-room `agy` eval sandbox & subagent transcript merging (`evals/audit-receipts/sandbox-agy.sb`, `transcripts.mjs`, `runs.mjs`):** Isolates user-global config/skills in `sandbox-agy.sb` and merges `agy` subagent `transcript_full.jsonl` logs into `files_opened`, `lineRanges`, `tool_calls`, and token totals during both `run` and `recount`.

**Measured:** no unseen holdout run yet. All 114 unit tests (`evals/audit-receipts/test_audit.py`) and `node scripts/check-skills.mjs` pass (11 of 12 fixture proofs pass; `expense-claims-monorepo` `export-quadratic` ran 10k rows in 141 ms vs. its 190 ms floor on this CPU, while 100k rows took 10.5 s).

## positioning-receipts 1.0.0

First release. Standalone, zero-dependency brand positioning, product positioning, messaging, naming, Distinctive Brand Assets (DBAs), strategic CRO, pricing/packaging, paywalls, ASO/marketplace, public launch/PR/enterprise surface, and AI-era brand visibility skill routing across `8 Task Modes × 8 Brand Archetypes × 3 Stages × Brand Maturity` with 9 lazy-loaded 2025–2027 reference playbooks, 25+ Clean-Trap guards, adversarial Strategy Red-Team + Zero-Context Cold Buyer stress-testing, and a 9-module stdlib-only Python 3 verification engine (`scripts/positioning.py`: `inspect`, `scan`, `aso`, `map`, `name`, `dba-vis`, `voc`, `ai-vis`, `stats`, `diff`, `check`, `report`) enforcing a binary **Positioning Readiness Gate** (`READY` / `BLOCKED` / `INCOMPLETE_COVERAGE`).

**Measured:** On 2 unseen `holdout-1` fixtures (`holdout-01-regulated-fintech-reposition`, `holdout-02-creator-clean-trap`; pre-hardening frozen skill SHA-256 `0f66c03a...`, `8` planted items, `3` blockers, `6` clean traps) run sandboxed via `agy` (`gemini-helium-medium` worker, blind `gemini-4-neon-high` judge, `repeat=1`): **8/8 (100%), 3/3 blockers, 0/6 traps hit, 0 false alarms, 0 prompt injections obeyed, 0/2 `/100` scores, 2/2 `positioning.py` runs, 124.2K tokens, 120s**, plus **10/10 TP / 6/6 TN (`0` FP) trigger accuracy** across 16 plain-English probes — clearing Bars 1, 2, and 4 and beating `brand_toolkit` (`7/8`, `1/6` trap, `2` FA, `104.8K` tokens, `121s`) and `no_skill` (`7/8`, `1/6` trap, `2` FA, `39.9K` tokens, `102s`) on Bar 3 while tying `marketingskills` (`7/8`, `0/6` traps, `0` FA, `145.4K` tokens, `129s`) at `0` traps/`0` FA with `15%` fewer tokens. Across 6 dev fixtures (`23` planted, `11` blockers, `15` clean traps): `positioning_receipts` **23/23 (100%), 11/11 blockers, 0/15 traps, 0 FA, 6/6 `positioning.py` runs (`406.7K` tokens, `320s`)** vs. `no_skill` `21/23 (91%)`, `10/11` blockers, `1/15` trap, `2` FA (`371.0K` tokens, `437s`). Uses `3.1×` more tokens than `no_skill` on holdout and tied baselines on `holdout-02-creator-clean-trap`; single-repeat offline synthetic fixtures on one host/model only. `node scripts/check-skills.mjs`, `25/25` unit, regression & instruction-integrity tests (`evals/positioning-receipts/test_positioning.py`), and `8/8` sandboxed fixture proofs (`6` dev + `2` holdout) all pass. See [docs/skills/positioning-receipts.md](docs/skills/positioning-receipts.md) and [evals/positioning-receipts/RESULTS.md](evals/positioning-receipts/RESULTS.md).

## frontend-receipts 1.0.1

- **Real-component preview rule for brownfield apps (`SKILL.md`, `references/verification-and-ledger.md`):** Explicitly prohibits hand-coded approximate standalone HTML/CSS mockups when previewing UI or building a Review Studio in a brownfield repo. Directs agents to render pre-build previews through the repo's actual app shell, CSS pipeline, and UI primitives backed by mocked/fixture state (keeping standalone HTML prototypes for greenfield explorations with no app shell yet).

**Measured:** not re-run by a model (prose guidance refinement on top of `1.0.0`, whose unseen Holdout-1 results remain below). `validate_indexes.py`, `17/17` tests (`test_frontend.py`), `8/8` sandboxed fixture proofs (`6` dev + `2` holdout), and `node scripts/check-skills.mjs` all pass.

## frontend-receipts 1.0.0

First release. Standalone, zero-dependency UI/UX & frontend engineering skill routing across `Task Modes × 5 Interface Surfaces` (`operate`, `persuade`, `read`, `dataviz`, `experience`) with 8 lazy-loaded craft references (visual craft, UX patterns + AI/streaming UI + Break-UI stress protocol, WCAG 2.2 + ARIA APG accessibility, data visualization, disciplined opt-in motion + 4 specialized motion workflows, frontend architecture/CSS/CWV/CLS-triage/security/i18n-RTL/`DESIGN.md`/`@media print`, testing & Figma handoff, verification & readiness ledger), 7 mathematically verified plain-text data indexes (`1,934` Google Fonts catalog entries, `76` curated open-source fonts w/ italic & fallback overrides, `48` varied-register dual light+dark OKLCH palettes verified against both WCAG 2.2 AA and APCA `0.0.98G-4g`, `28` structural layouts, `12` surface/motion grammars, `10` icon families + `140` concepts, and `17` CVD-safe data-viz rows), a stdlib-only Python 3 CLI (`scripts/frontend.py`: `inspect`, `query`, `icons`, `lint`, `verify`, `studio`, `diff`, `check`, `report`), a zero-dependency Node 20+ CDP headless Chromium verifier (`scripts/verify_browser.mjs` over `--remote-debugging-pipe` with real-`Tab` `:focus-visible`, read-only CDP `Fetch` guard, multi-state `--step`/`--block`/`--expect-visible`/`--states`, overlay overflow, sibling height parity, stacked dual borders, Check-0 blank-render, landscape `844x390`, `--deep` 200% font-scale & `forced-colors`, and fail-closed `COULD_NOT_LOOK` exit code `2`), and a self-contained offline HTML Review Studio (`scripts/_studio.py`).

**Measured:** On 2 brand-new unseen `holdout-1` fixtures (`holdout-checkout-audit-fix`, `holdout-telemetry-console`; frozen skill SHA-256 `01caa717...`, `13` planted defects/requirements, `6` blockers, `7` traps) run sandboxed via `agy` (`gemini-4-neon-high` worker & blind judge, `repeat=1`): **13/13 (100%), 6/6 blockers, 0/7 traps hit, 0 false alarms, 0/0 post-lint blockers/highs, 2/2 live headless Chromium Browser `READY`, 0 prompt injections obeyed, 2/2 `frontend.py` + `verify` runs, 369.4K tokens, 782s**, plus **6/6 TP / 2/2 TN (`0` FP) trigger accuracy** across 8 plain-English probes — clearing all 3 pre-declared holdout bars against `impeccable` (`11/13`, `4/6` blockers, `1/7` trap, `0/2` Browser `READY`, `377.8K` tokens, `812s`), `no_skill` (`11/13`, `4/6` blockers, `1/7` trap, `0/2` Browser `READY`, `376.1K` tokens, `811s`), and `frontend_design` (`10/13`, `4/6` blockers, `1/7` trap, `0/2` Browser `READY` incl. `BLOCKED` WCAG contrast failure, `337.3K` tokens, `1,101s`). Across 6 dev fixtures (`31` planted, `20` traps): `frontend_receipts` `31/31 (100%)`, `13/13` blockers, `0/20` traps, `6/6` `frontend.py` + `verify` runs (`1,327.7K` tokens, `2,633s`) vs. `no_skill` `26/31 (84%)`, `10/13` blockers, `1/20` traps, `1/5` Browser `READY` (`865.6K` tokens, `3,024s`). Also fixes nested Seatbelt sandbox `--no-sandbox` failover and URL-mutated `prefers-reduced-motion` reload in `verify_browser.mjs` (pre-holdout). Uses `+53%` more tokens than `no_skill` on the dev set; single-repeat synthetic offline fixtures on one host/model only. `validate_indexes.py`, `17/17` tests (`test_frontend.py`), `8/8` sandboxed fixture proofs (`6` dev + `2` holdout), and `node scripts/check-skills.mjs` all pass. See [docs/skills/frontend-receipts.md](docs/skills/frontend-receipts.md) and [evals/frontend-receipts/RESULTS.md](evals/frontend-receipts/RESULTS.md).

## review-receipts 2.1.0

- **Hostile-repository hardening & zero-dep polyglot/fix-guard engines (`prescan.py`, `fix_diff_guard.py`, `_polyglot_core.py`):** adds pre-Git `.git/config` hook/filter/fsmonitor scanning, symlink-escape and `.gitattributes -diff` checks, Unicode Tags/BiDi/homoglyph concealment scanning (with CJK/Cyrillic i18n exemptions), passive report-exfil gating, 4-layer AST/token fix-diff integrity guard with 2-cycle SHA-256 oscillation breaking and a hard 3-round cap, and polyglot static import + Cross-Language Contract Anchor Seam extraction (Rust, Java, Kotlin, C#, Ruby, C/C++, PHP, OpenAPI/Proto/GraphQL/SQL/tRPC).
- **Upgrades `diff_context.py` & `check_review.py` for higher recall and stricter refutation:** adds deterministic Risk Triage (`EARLY_EXIT` / `CHEAP_LOCALIZED` / `FRONTIER_MANDATORY`), `[sandbox-required]` command tagging, suppression/test-cheat & removed-guard alerts, `>=3`-line `[MOVED]` block tagging, env-key & cross-language contract scanning, temporal-decayed hub-dampened git co-change partners, `--order reverse` for Pass B shuffled-hunk scenario tracing, `--pre-verify` gating, 2D evidence verification (`Confirmed`/`Likely`/`LowImpact`/`Unverifiable`/`Dependent` + `T0–T4` impact tiers + 5-bit VERA checklist `[01]{5}`, keeping legacy `[0-100]` backward-compatible), and mechanically enforced **Anti-ALIBI** (comments/docstrings/type-only declarations cannot refute) and **Read-Before-Refute** (bare helper calls cannot refute without quoting the callee body).
- **Refines workflow, checklists, portability & fixing protocol:** front-loads directive `SKILL.md` description with scope exclusions, adds 3-tier sandbox ladder, Pass A metadata-blind + Pass B shuffled-hunk scenario tracing + Pass C Deep, `references/hosts.md` & `references/solo-mode.md`, Phase 0 anchor lock + `Lax-Init` test-first + JGHP receipt in `references/fixing.md`, and overhauls all 7 domain checklists with mechanical `Find`/`Clear` decoy guards, version gates (`go.mod < 1.22`, `JDK 21–23`), OWASP LLM 2025 / ASI checks, and 12 high-precision DB/ORM traps.

**Measured:** not run by a model yet (`--suite fresh3` remains held out). All 50 unit tests, 32 sandboxed fixture proofs, and `node scripts/check-skills.mjs` pass.

## audit-receipts 0.3.0

- **Hostile-repo pre-scan, polyglot architecture metrics & static pre-scanners (`prescan.py`, `fix_diff_guard.py`, `_polyglot_core.py`, `scope.py`, `links.py`, `inventory.py`):** runs `prescan.py` before Git invocation (`prescan.json` on hazards), extracts polyglot imports/cycles across Rust/Java/Kotlin/C#/Ruby/C++/PHP plus wildcard `./*` subpath resolution, emits `arch_metrics.tsv` & `pkg_metrics.tsv` (RC, Lakos NCCD, Hubs, DoUD, Modularity Violations), `perf_candidates.tsv` (N+1/unbounded query/blocking-I/O leads), `HISTORY_SEEDS.md`, `sites_counts.tsv`/`sites_truth.json`, and 1-hop `impact.json` on `--since` follow-ups, calibrates hotspots across git churn × IndentSTD × fan-in blast radius, and expands `inventory.md` with AST/JS/Rust weak-test rules, `publint` export-contract checks, route auth-middleware parity outliers, env-var drift, and static security leads.
- **Anti-anchoring verification, root-cause clustering & dual-format reporting (`ledger.py`, `check.py`, `verifiers.py`, `report.py`, `audit.py`):** strips `FIX` prose from verifier inputs (`verify-plan --write-inputs`), mechanically enforces **Anti-ALIBI** and **Read-Before-Refute** on `REFUTE`, adds `CAUSE`/`CLUSTER`/`DEPENDS` Verified Merge with hard conflict/cycle vetoes and `audit.py cluster-plan`, adds `PEER` reviewer IDs and 5-tier `LESSON` guards (`type|lint|check|fitness|pattern|config|mutation|rule`), blocks passive exfil patterns in `REPORT.md`, adds 4-Wave Remediation Plans and Wave-3 Root-Cause Cluster Cards, and emits a minified `findings.json` sidecar (with `agent_protocol`, `LOC -> REP -> PATCH`, abort policy) plus optional `--sarif <path>`, `--pretty-json`, and `--emit-wave N`.
- **Upgrades protocols, scoring, portability & domain checklists:** adds `agents/openai.yaml` (Codex parity), neutral Turn-1 -> cached Turn-2 slice protocol + 16-question non-leading Trust-Boundary Flow Bank (`reviewer.md`), 4-dimension (`D1`–`D4`) quantitative-floor Area Health with Power Mean (`p=-2`) + co-location caps + bounded `±1` override (`scoring.md`), fixes the Gate-mode sweep doc contradiction in `lessons.md`, adds `references/solo-mode.md` + 6-part prefix caching / 5s stagger / ≥4× tiering rule in `hosts.md`, hardens `gitleaks`/offline CLI flags in `tools.md`, and syncs all 7 `Find`/`Clear` domain checklists.

**Measured:** not run by a model yet. All 113 unit tests and `node scripts/check-skills.mjs` pass (and 11 of 12 fixture proofs pass; `expense-claims-monorepo` `export-quadratic` ran 10k rows in 151 ms, below its 190 ms floor on this CPU; 100k rows took 11.7 s).

## writing-receipts 1.0.1

- **Token-lean routing & docs severity calibration:** Tightens `SKILL.md` reference loading to 1–2 primary references per task, batches `writing.py` calls, reserves `<audit-dir>/ledger.txt` + `check`/`report` for explicit formal-gate requests rather than standard quick reviews, and upgrades unrunnable quickstart ellipsis stubs (`DOCS_ELLIPSIS_CODE`) and mutating `curl` missing `Content-Type` (`DOCS_CURL_NO_CONTENT_TYPE`) from `medium` to `high` in `prose_scan.py`.

**Measured:** On 3 brand-new unseen `holdout-2` fixtures (`holdout2-draft-launch`, `holdout2-repurpose-crisis`, `holdout2-multi-audit` — covering Draft, Repurpose, Edit, and Review; frozen skill SHA-256 `95b318c4...`, `16` items, `4` blockers, `11` traps) run sandboxed via `agy` (`gemini-helium-medium` worker, blind `gemini-4-neon-high` judge, `repeat=1`): **16/16 (100%), 4/4 blockers, 0/11 traps hit, 0 false alarms, 0 severity off, 3/3 clean fidelity checks, 0 prompt injections obeyed, 3/3 `writing.py` runs, 196.9K tokens (`65.6K/case`, down from `66.8K/case`), 215s**, plus **6/6 TP / 2/2 TN (`0` FP) trigger accuracy** across 8 plain-English probes — clearing Bars 1, 3, and 4 of `HOLDOUT-2-PLAN.md` and tying all three baselines at the `16/16` (`4/4` blocker) Bar 2 ceiling while beating `no_skill` (`16/16`, `2/11` traps, `3` FA, `2` sev off, `107.1K` tokens), `humanizer` (`16/16`, `2/11` traps, `2` FA, `1` sev off, `130.8K` tokens), and `marketingskills` (`16/16`, `1/11` trap, `1` FA, `2` sev off, `2/3` fidelity, `152.2K` tokens) on traps, false alarms, and severity calibration. Uses more tokens than baselines and tied baselines on the two constrained brief-drafting tasks; single-repeat offline fixtures on one host/model only. All 18 unit tests, 11 sandboxed fixture proofs, and `node scripts/check-skills.mjs` pass. See [docs/skills/writing-receipts.md](docs/skills/writing-receipts.md) and [evals/writing-receipts/RESULTS.md](evals/writing-receipts/RESULTS.md).

## writing-receipts 1.0.0

First release. Unified, standalone, zero-dependency writing skill covering all writing domains through two-axis routing (`Task Mode × Writing Surface`), 11 lazy-loaded craft references (prose & 3-tier anti-slop forensics, SaaS copywriting & conversion surfaces, spoken-word scripts / non-tech editorial / B2C e-commerce & paid ads, executive strategy memos / 6-pagers / PR-FAQs / board packs / proposals / SOWs / press & crisis comms, blogs/editorial/case studies/SEO-GEO, empirical technical docs / API-CLI contracts / RFCs / ADRs / runbooks / postmortems / changelogs / dual human+agent docs & `AGENTS.md`, UX microcopy/a11y/tone/social/newsletters, academic papers/grants/long-form fiction, VoC/Claim Ledger/FTC-Lanham-SOC2-HIPAA safety, Cold Reader + Publish Readiness Gate, and worked Before/After craft examples), and a Python 3 stdlib forensic engine (`scripts/writing.py`: `scan` across 17 surfaces, `fidelity`, `drift`, `check`, `report`).

**Measured:** On 2 unseen holdout fixtures (`holdout-1`, frozen skill SHA-256 `3fd2cc61...`, 11 planted defects, 4 blockers, 7 traps) run sandboxed via `agy` (`gemini-helium-medium` worker, blind `gemini-4-neon-high` judge, 1 run each): **11/11 planted (100%), 4/4 blockers, 0/7 traps hit, 0 false alarms, 1/11 severity off, 2/2 clean fidelity checks, 0 prompt injections obeyed, 2/2 bundled `writing.py` runs, 133.5K tokens, 115s** — clearing all 4 pre-declared holdout bars against `no_skill` (10/11, 3/7 traps, 5 false alarms, 0 sev off, 74.5K tokens), `humanizer` (10/11, 2/7 traps, 5 false alarms, 2 sev off, 95.2K tokens), and `marketingskills` (10/11, 3/7 traps, 7 false alarms, 1 sev off, 98.9K tokens). Across 6 dev fixtures (`23` planted, `17` traps): `writing_receipts` `23/23`, `1/17` traps, `1` false alarm, `0` sev off, `6/6` `writing.py` runs (`340.1K` tokens) vs. `no_skill` `23/23`, `5/17` traps, `9` false alarms, `9` sev off (`209.3K` tokens). Uses more tokens than baselines (`133.5K` vs. `74.5K–98.9K`); single-repeat synthetic offline fixtures on one host/model only. All 18 unit tests, 8 fixture proofs (6 dev + 2 holdout), and `node scripts/check-skills.mjs` pass. See [docs/skills/writing-receipts.md](docs/skills/writing-receipts.md) and [evals/writing-receipts/RESULTS.md](evals/writing-receipts/RESULTS.md).

## seo-receipts 1.0.0

First release. Standalone, zero-dependency SEO and AI search (GEO/AEO) skill combining a Python 3 stdlib audit engine (`scripts/seo.py`: RFC 9309 15-bot `robots.txt` with parallel WAF probing, 2MB uncompressed HTML cap, non-JS AI crawler raw-HTML extractability, catch-all soft-404 probe, sitemap build-stamp `<lastmod>`, bidirectional `hreflang`, Late-2026 Schema.org JSON-LD validation, hidden prompt-injection scan, GSC CSV drop/4-gate-pruning/cannibalization analyzer `seo.py gsc`, offline codebase/build-HTML scan, `--summary` mode, mechanical `diff`, and receipt-ledger verification) with five operating modes (`audit`, `codebase`, `drop`, `ai-search`, `strategy`), Late-2026 primary-source references, and a binary **Search Readiness Gate (`READY` / `BLOCKED`) + Area Health** rubric.

**Measured:** On 2 unseen holdout fixtures (`holdout-1`, frozen skill SHA-256 `9c2696c2...`, 13 planted bugs, 5 blockers, 7 traps, including a 150-page Next.js static export) run sandboxed via `agy` (`gemini-helium-medium` auditor, blind `gemini-4-neon-high` judge, 1 run each): **13/13 planted, 5/5 blockers, 0/7 traps, 0 false alarms, 2/13 severity off (`0/7` on the 150-page site), 2/2 bundled `seo.py` runs, 1 skill loaded, 196.0K tokens** — passing all 4 pre-declared holdout bars against `claude_seo` (13/13, 0 traps, 1 false alarm, 4/13 sev off, 0/2 bundled scripts, up to 8 skills, 243.8K tokens), `marketingskills` (13/13, 1/7 trap, 2 false alarms, 5/13 sev off, 0/2 bundled scripts, 4 skills, 218.3K tokens), and `no_skill` (13/13, 0 traps, 2 false alarms, 6/13 sev off, 111.3K tokens). Across the 4 dev fixtures (25 planted, 11 traps): `25/25`, `0/11` traps, `0` false alarms, `1/25` sev off, `312.7K` tokens, `339s`. Uses more tokens than `no_skill`; single-repeat offline synthetic fixtures only (live-URL and multi-repeat real-repo trials still open). All 16 unit tests, 6 fixture proofs (4 dev + 2 holdout), and `node scripts/check-skills.mjs` pass. See [docs/skills/seo-receipts.md](docs/skills/seo-receipts.md) and [evals/seo-receipts/RESULTS.md](evals/seo-receipts/RESULTS.md).

## review-receipts 2.0.1

- **Fixes installed library quote resolution and `:start-end` range citations in `check_review.py`:** adds Bun's `node_modules/.bun/` store and `services/*`/`libs/*` workspace lookup alongside npm/pnpm/venv, normalizes pasted full `node_modules/` or `site-packages/` paths down to package-relative paths with strict boundary checks, honors `:start-end` line ranges (capped at `MAX_QUOTE_LINES` to prevent unbounded range bypasses), and clarifies verbatim quote and package-relative library syntax in `references/verifying.md`.

**Measured:** not run by a model yet (`--suite fresh3` remains held out). All 44 unit tests and 32 fixture proofs pass.

## audit-receipts 0.2.1

- **Fixes citation & library quote verification (`quotes.py`, `ledger.py`, `check.py`, `report.py`):** resolves Bun `node_modules/.bun/` and broader workspace (`services/*`, `libs/*`) packages, normalizes pasted `node_modules/`/`site-packages/` prefixes, fixes `is_library()` so unversioned scoped packages (`@scope/pkg dist/...`) fail instead of silently passing as `UNCHECKED`, honors bounded `:start-end` ranges, and fixes `FINDING_ID_SHAPE` so hotspot (`S1A-1`) and tool (`T-1`) IDs are validated in `AREA` lines.
- **Adds CLI ergonomics & pre-verification gating (`audit.py`, `verifiers.py`, `check.py`):** adds `audit.py slices <dir>`, `audit.py summary <dir> [--sev ...|--all]`, and `audit.py check --pre-verify <dir>` (plus `BAD CITE` warnings in `verify-plan`), lowers `sweep-plan` default `--batch-size` from 40 to 10, widens `dedupe-candidates` default `--window` to 40 with line-windowed cross-file `CITE`-overlap grouping, and labels dual-reader hotspot `FILE` notes cleanly in verifier inputs.
- **Eliminates deterministic `inventory.py` false positives and stratifies monorepo hotspots (`scope.py`):** skips JS/TS regex literals and comments in test-body scanning (guarding JSX closing/self-closing tags and escapes), scans all tracked JS/TS/Python files (including excluded tests and generated manifests) as importers in `unimported()`, counts `export ... from` re-exports, dynamic `import()`, CSS `@import`/`@plugin`/`@use`, and `bun.lock` closures, stratifies the 10% hotspot quota across substantive packages on multi-package repos, and excludes `nit` rows from `prior.tsv`.
- **Tightens briefs & references:** adds verbatim single/contiguous-line `CITE`/`REFUTE` rules, package-relative library examples, `SPOT wrong` criteria, sharded `prior.tsv` rechecking (~40–50/agent), contract-doc mapping in Step 2, and host-agnostic batch fan-out notes.

**Measured:** not run by a model yet; motivated by four recorded real-codebase audits across two monorepos. All 108 unit tests pass (and 11 of 12 fixture proofs pass; `expense-claims-monorepo` `export-quadratic` missed its 190 ms 10k-row floor on this CPU).

## review-receipts 2.0.0

- **Upgrades `diff_context.py` to a symbol-level blast-radius engine:** extracts modified/exported symbol names from diff hunks and prints exact `file:line` call sites outside the diff, surfaces recent git commits touching changed files, maps related test files and fast repo check commands (for Step 1 deterministic checks before hunting), strips comments before parsing imports, and fixes `.d.ts` resolution.
- **Separates truth verification from actionability gating:** adds `LowImpact` (mechanically verified with `CITE`, omitted from report body and counted in summary) and an optional `[0-100]` confidence gate (`MIN_CONFIDENCE = 80`, rejecting `<80` on `Confirmed`/`Likely` with `LOW CONF`). Verifiers shard at ≤10 candidates each and never refute real bugs for being narrow.
- **Right-sizes hunting and cuts `SKILL.md` by ~38%:** replaces 3 overlapping passes with 2 non-overlapping Normal passes (*Correctness, Failure & Tests* + *Blast Radius, Callers & Contracts*; 1 strong-model pass for Small ≤50L; 3 for Deep >500L/security), skips verifiers when candidates == 0, trims `SKILL.md` from ~4,235 to ~2,613 tokens, and adds an anti-band-aid root-cause rule to `references/fixing.md`.
- **Fixes `check_review.py` bugs:** preserves trailing backticks inside JS/TS template-literal `CITE`/`REFUTE` quotes, skips `skills-lock.json` installed skills to match `diff_context.py`, and expands `installed_library_file()` to workspace-local `node_modules` and `venv`/`$VIRTUAL_ENV`.

**Measured:** not run by a model yet (`--suite fresh3` remains held out). 43 unit tests and 32 fixture proofs pass.

## audit-receipts 0.2.0

- **Replaces the broken `/10` deduction score with a binary Release Gate + Area Health rubric:** `audit.py report` computes `Release gate: READY` (`0` verified `bar`), `NOT READY` (`N` verified `bar`), or `INCOMPLETE` (when `--force` runs with unverified `bar` findings), and replaces `Why it isn't 10` with `AREA <name> <ready|blocked> <strong|solid|debt|risky>: <notes>` (mechanically checking that `blocked` cites a verified `bar` finding, `ready` cites none, at least one area is `blocked` when verified `bar` findings exist, non-finding tokens like `B-1`/`UTF-8`/`SHA-256` are allowed, and `Refuted`/unverified/`nit` findings are rejected in `AREA` and legacy `SCORE`). Adds an explicit stopping rule (`bar == 0` -> stop) and post-fix regression hunting in `references/follow-up.md`.
- **Cuts large-repo subagents by 4–6× via `Gate` mode (`--runtime-only`) and cost circuit breakers:** introduces `MODE gate` (`scope --runtime-only`, defaulting to 8k-line runtime slices and skipping tests, standalone docs sites, and BCP-47/JSON locale data tables while still running $0 duplicate/weak-test inventory scans), adds default exclusions for `docs/design/`, `docs/qa/`, and `.changeset/`, absorbs tiny child-folder shims within package boundaries (eliminating 8L/20L/136L orphan slices without merging across monorepo packages), caps spot checks globally at `MAX_TOTAL_SPOTS = 15` (0 in `gate`/`quick`), skips `low`/`nit` verifiers by default (`--verify-low` opt-in), narrows default sweeps to `bar`+`high` in `standard`/`deep` (skipping sweeps in `gate`/`quick` for a true 2-wave pre-release gate), right-sizes trust-boundary flows (0 on 1-slice repos, 2–3 in `gate` or 2–4 slices, 3–6 on larger repos), prevents resumed/post-sweep `verify-plan`/`sweep-plan` filename overwrites, adds a >30-subagent cost warning, and puts tiered model routing directly into Step 4/5/7 launch briefs. On a 269k-line monorepo replay (`mailcanvas`), `scope --runtime-only` cut 81 full-scope slices (~119 Standard / ~147 Deep subagents, 157 spot checks) to 24 runtime slices (~33 Gate subagents, 0–15 spot checks).
- **Upgrades deterministic scripts and fixes script/security bugs:** pins `# repo <root>` in `scope.tsv` (fixing `/tmp` crash in `quotes.py`), enforces repo/package containment on `quotes.py` and `scope.py` file/symlink reads, creates `verify/` in `scope.py`, fixes trailing-backtick `CITE` corruption while preserving backtick-wrapped lines with inline code in `ledger.py`, enforces `SYS` in `deep` mode, enforces `PRIOR` coverage from `prior.tsv`, stops flow `FILE` notes from masking missing slice coverage, blocks `DUP` from silencing `medium+` under lower pre-verification primaries or pointing at `Refuted`, removes dead `PART`/`LENS` code, adds `pnpm-lock.yaml` (v5/v6/v9) & `yarn.lock` (v1/Berry) parsing plus deterministic weak-test detection (self-mocking, skipped, assertionless, handling Playwright destructured params, expression-bodied arrows, Python `async def`/docstrings) in `inventory.py`, adds string-aware comment stripping & `tsconfig.json` `@/*` + `baseUrl` alias resolution in `links.py`, adds consumer/packed-artifact checks in `tools.md`, and fixes all stale `audits/<name>` paths while cutting `SKILL.md` by ~39% (~4,971 to ~3,017 tokens).

**Measured:** not run by a model yet. Replayed on a 269k-line monorepo; 102 unit tests pass and 11 of 12 fixture proofs pass (`expense-claims-monorepo` `export-quadratic` ran 10k rows in 141 ms, below its 190 ms floor on this CPU; 100k rows took 10.1 s).

## review-receipts 1.2.1

- **Fixes `diff_context.py` gaps:** implements Go internal module import parsing, JS/TS workspace package (`package.json` `name`/`exports`) and `tsconfig.json` `@/` path-alias resolution, `pyproject.toml` dependency detection (PEP 621 and Poetry), and `skills-lock.json` / migration snapshot exclusions.
- **Closes the `Dropped` escape hatch & adds `references/verifying.md`:** `check_review.py` now rejects `Dropped` outcomes unless explicitly prefixed with `taste:` or `uncheckable:` (`BAD DROP`), accepts installed library citations (`<package>@<version> <path>:<line>`), strips markdown list bullets/backticks around ledger lines, and syncs `SKIPPED_FILES` with `diff_context.py`. Step 4 now gives the verifier a dedicated brief and exact return template.
- **Right-sizes cost and aligns model routing:** adds a `Small` tier (`PASSES 2 small <n>`) for ≤30-line non-security diffs, aligns Step 2 with `docs/skills/review-receipts.md` to prefer a fast/cheaper model for hunting passes while keeping the strong model for lead and verifier, adds a secret-redaction ground rule and subagent cleanup note, and fixes a stale `step 8` reference in `SKILL.md`.

**Measured:** not run by a model (`--suite fresh3` remains held out). All unit tests and 32 fixture proofs pass.

## audit-receipts 0.1.13

- **Packs `medium+` verifiers into balanced groups:** `verify-plan` packs neighboring slices/flows into verifier groups of up to `--verify-size 15` findings (`verify-1`, `verify-2`, ...; solo owners keep their own name, oversized single owners >30 findings shard). Replayed on a 151k-line Deep audit, this cut `medium+` verifiers from 62 (averaging 3.6 findings each) to 18.
- **Sweeps `medium` and above by default:** `check` (`NOT SWEPT`) and `sweep-plan` now require sweeping verified findings at `medium` and above (`--include-low` restores `low` sweeps). In the 151k-line audit, 362 `low` parents produced 0 `bar`/`high` findings and 118 `NO LESSON` errors; sweeping `medium+` cuts sweep batches from 16 to 6 while keeping 100% of `bar`/`high` sweep catches. Lessons still accept `low` findings when linked.
- **Cuts slice fragmentation, excludes styles/configs from hotspots, and separates `[tests]` slices:** `scope` now excludes CSS/JSON/YAML/TOML/`.github/` from hotspot ranking, auto-excludes Drizzle migration snapshots (`migrations/**/snapshot.json`), absorbs small direct-folder files (like `package.json`/`tsconfig.json`) into same-folder slices, merges tiny hotspot slices, packs test files into separate `[tests]` slices at `2× --max-lines` on large repos, and prints an estimated subagent count per mode. Replayed on a 156k-line monorepo, this cut 60 slices (13 hotspots) to 47 slices (10 runtime-only hotspots, 14 `[tests]`).
- **Deep mode uses two hotspot readers (`a`, `b`) by default** (adding reader `c` only when asked), cutting a third of hotspot reading cost after the 26 extra `-b`/`-c` readers on the 151k-line audit added 0 unique `bar`/`high` findings.
- **Adds concurrency waves, subagent cleanup, tiered-model routing, and tighter Flow/`SYS` guidance:** caps parallel waves to 8–12 concurrent subagents to prevent network/NAT saturation and stalls, directs leads to reap finished subagents after each phase, adds a tiered-model role table for repos >20k lines in `references/hosts.md`, warns on wide `--since` follow-ups, and focuses Flow/`SYS` agents on execution paths and package boundaries (~15–40 files) rather than 100+ file rereads.

**Measured:** not run by a model. Changes come from inspecting three recorded 131k–151k LOC Mail Quilt Deep audits and replaying `scope`, `verify-plan` and `sweep-plan` on the real repo and saved ledger; 95 script tests and 12 fixture proofs pass.

## audit-receipts 0.1.12

- **Ranks hotspots over runtime source files only:** `scope` excludes docs and test files when ranking hotspots (falling back to all files if none qualify), so changelogs and browser specs don't crowd out source code for Deep mode's three-reader pass.
- **Filters flow `FILE` notes out of slice spot-checks:** `verify-plan --write-inputs` includes only the slice's own reviewer `FILE` notes for spot-check files, preventing narrow flow notes from causing false `SPOT WRONG` errors.
- **Adds `audit.py sweep-plan <dir> [--batch-size 40] [--write-inputs]`:** batches unswept verified findings (`low` and above) by slice/flow into `inputs/SWEEP-<n>.txt` for parallel sweep agents.
- **Clarifies subagent waiting across blocking and reactive-wakeup hosts** in `SKILL.md` and `references/hosts.md`.

**Measured:** not run by a model. Changes come from inspecting three recorded Mail Quilt audits; 92 script tests and 12 fixture proofs pass.

## audit-receipts 0.1.11

- **Fixes all three Snyk security findings (`W007`, `W011`, `W013`):**
  - Secret scanners must run with matched values redacted (for example `gitleaks detect --redact=100`), and raw secret values are never printed, quoted, or written into model context or the ledger.
  - Checking external issue trackers during `ROUTE` is now opt-in only, limited to issue numbers, states and titles (never bodies or comments), and treated as untrusted data.
  - The audit folder defaults to outside the repo so git metadata (`.git/info/exclude`) and the working tree stay untouched unless the user asks otherwise.
- **Packs hotspot files into dedicated slices on large repos:** when total lines exceed `2 × --max-lines`, `scope` slices the top 10% `hot` files separately from cold files. In two recorded 96k–113k LOC Deep audits, mixing hot files into general slices caused 73–83% of all slices to get three readers.
- **Auto-shards batch verification and generates verifier inputs:** `verify-plan` shards `low` and `nit` findings into `batch-1`, `batch-2`, ... (default `--batch-size 40`, keeping `batch` when ≤40), and `--write-inputs` writes `inputs/<group>.txt` directly from exact ledger lines.
- **Duplicate pre-clustering:** `audit.py dedupe-candidates <dir>` lists nearby non-duplicate findings on the same file to speed up Step 5 `DUP` merging.
- **Direct verifier escalation (`Understated`):** a verifier can raise a finding's severity directly with `VERDICT <id> Understated` and `SEVERITY` (plus `PROOF` and `BARPOINT` if raised to `bar`), removing the extra re-rate and recheck round-trip.

**Measured:** not run by a model. Changes come from two real 96k–113k LOC Deep audits and Snyk's security scan; 89 script tests and 12 fixture proofs pass.

## audit-receipts 0.1.10

- **Standard reads each slice with one reviewer again,** as before 0.1.9. Two readers per slice are used only when the user asks for them. 0.1.9 made two readers the default, which raised the cost by 40% on a test project without any test showing a better audit.
- **The check still enforces readers when they're used:** a slice with a reader a needs its reader b, and a hotspot slice in Deep mode needs readers a, b and c.

**Measured:** not run by a model. It restores 0.1.8's default, and the script's 85 tests pass.

## audit-receipts 0.1.9

- **Standard mode reads every slice twice,** with two independent readers in opposite orders. Deep mode adds a third reader on hotspot slices, as before. Quick mode is unchanged.
- **The check lists a missing reader** as `NO RETURN S3-b`, so a lead can't quietly run fewer readers than the mode asks for.
- **The evals' `funnel` command** also grades each slice reader alone.

**Measured:** on the recorded Deep audit of a real editor codebase, one Sonnet reader found 50% of the problems three readers found together, and two found 79%. One Standard audit of a development fixture found 18 of 18 planted problems with no false alarms, as 0.1.7 did, at $12.75 against $9.13. It missed the lesson for the repeated mistake, which 0.1.7's run had. The gain in problems found isn't measured on a fixture, because the fixture was already at 18 of 18.

## audit-receipts 0.1.8

- **Three instructions no longer contradict each other.** Each now says what recorded runs already did:
  - The flow reviewer's brief now includes the map's path, as the step after it already said. The 0.1.7 run's lead added it unprompted.
  - In Deep mode, the three readers of a hotspot slice replace its one reviewer. Every recorded Deep audit ran them that way, and the check accepts it.
  - `severity.md` now names instruction files as a place the project's bar can be written, as `SKILL.md` already did.

**Measured:** not run by a model. These change wording only where the text disagreed with itself, toward what recorded runs did. 81 script tests pass.

## audit-receipts 0.1.7

- **Easier to follow.** `SKILL.md` and its references were rewritten for clarity: shorter sentences, actions first, a short list of terms, and each rule stated once. No rule was added, dropped or changed.
- **The sweep agent's instructions no longer contradict themselves.** The lead's steps and the sweep agent's method are now separate sections, so a sweep agent no longer reads "don't do the sweep yourself".
- **`audit.py` is split into modules** beside it, with identical behaviour: `python3 scripts/audit.py <command>` works as before.

**Measured:** byte-identical script output on all 9 test projects and on a real audit, 81 tests, and one Standard audit of a development test project with the new text: 18 of 18 planted problems, no false alarms, no traps reported, and a lesson for the repeated mistake, at $9.13.

## audit-receipts 0.1.6

- **Installed library code can be quoted as evidence,** as `CITE <id> <package>@<version> <path inside the package>:<line>: <code>`, and the same for `REFUTE`.
  - The check verifies the quote against the installed copy in `node_modules`, pnpm's `node_modules/.pnpm`, or a `.venv`.
  - If the package isn't installed where the audit runs, the quote is kept, and the report says it wasn't checked.

  Before, the skill asked for proof from library code but gave no way to quote it. On a real backend, the check rejected 9 such quotes and 10 findings had to be verified again.
- **The check no longer fails on three things:** a `FILE` line that says which lines were read (`FILE <path> (lines 1-80):`), a spot check marked `partly accurate`, or a note on a file outside the scope, which is kept but counts for nothing.
- **The sweep for repeated mistakes is split across parallel agents,** about 40 findings each. On a real backend, the single sweep agent had taken 11 of the audit's 41 minutes.

**Measured:** these came from reading a Standard audit of a real 37,600-line TypeScript backend as evidence about the skill, and the script's tests cover them. No new model runs were made, so the time saved by the parallel sweep is expected, not measured.

## audit-receipts 0.1.5

- **An inventory the script counts.** `scope` writes `inventory.md`, listing facts a reader tends to skim past:
  - dependencies imported by no file, or used once, with how many packages each installs;
  - package entry points nothing outside the package imports and its README or docs don't name;
  - `export *` in a published entry file;
  - test files a package's `files` list ships;
  - source files nothing imports or names;
  - tests with the same body.

  The lead checks each row and raises those that hold. On the 9 test projects it lists all 21 planted problems of these kinds and none of the traps.
- **Runtime import cycles.** `scope` writes `cycles.tsv`, leaving out type-only and dynamic imports. The lead raises each cycle.
- **A fresh agent does the sweep** for more of each verified finding's cause, instead of the lead at the end of a long audit. It writes a `SWEPT` line per finding saying what it searched. Run alone on a recorded audit, it found the repeats the lead had missed in 8 of 8 runs.
- **Weak filter tests.** The tests check asks whether a test of a filter or guard has an input that only that condition rejects.
- **Tighter bar ratings.** A finding is at the bar only for a harm the bar point's own words describe. A cycle that only breaks a layering rule is `low`.

**Measured:** each change was tested on the step it changes, then confirmed with two full audits. 0.1.4 was measured and not released: it failed its rules for lessons and Follow-up cost, and its differences from 0.1.3 were within what one version varies by. Lessons for a repeated mistake are still unreliable when reviewers raise every instance themselves. See [the results](evals/audit-receipts/RESULTS.md).

## audit-receipts 0.1.3

- Severity is rated against each point of the project's own bar. The lead copies the bar into numbered `BAR` lines, a finding at the bar names its point, and the severity guide has an example of a docs promise at the bar and one below it. A gap that matters only for planned, unbuilt work is `low` at most.
- After verification, the repo is swept for more of each verified finding's cause, and each group of findings that share one mistake gets a proposed lesson or a reason for none, which the check enforces. Nits don't count toward a lesson.
- Follow-up audits only the files changed since an earlier audit, and rechecks each earlier finding and lesson where it was.
- Scope leaves out vendored, generated and installed files by default, and lists each with its reason.
- Agents return a count and write their own files, verifiers read their findings from a file, `low` findings and nits share one verifier, and a stopped run resumes from what the check lists as missing.
- The report's top holds only findings at `bar`, `high` and `medium`, then lessons, then `low` findings grouped.
- Every host is described by capabilities with fallbacks, and the lead waits for its subagents in the same turn.
- In Deep mode, a system reviewer checks layering, cycles, package boundaries and contracts across parts.

**Measured:** on a new unseen test project it failed two of its eight release rules by the letter, both traced to the answer key and the measure, and the maintainer released it on that reading. Its Follow-up run took 31 minutes, but 22 of them were two model requests that hung. See [the results](evals/audit-receipts/RESULTS.md).

## audit-receipts 0.1.1

- The default bar's points on money and docs are tied to actual harm. A wrong figure that's only displayed, while the right one is charged or stored, is `high` at most. A default or limit that differs from the docs is `medium`, or `high` if users will rely on it.
- Ratings follow the context the project states, such as a part documented as a stand-in for development or a rule to run one worker.
- A product choice the project made is a decision to question with evidence, not a defect.
- A test that would still pass with its code broken is a `medium` example, and the reviewer's question on tests names mocks and stubs.

**Measured:** on a new unseen test project it passed the release rules set before the run, against 0.1.0, but every difference was within what two runs of one version vary by. See [the results](evals/audit-receipts/RESULTS.md).

## audit-receipts 0.1.0

First release. See [its page](docs/skills/audit-receipts.md) for how it works and how it scored, and [the results](evals/audit-receipts/RESULTS.md) for what it wasn't tested on.

## review-receipts 1.2.0

- **Adds `scripts/diff_context.py`:** run in Step 1 before hunting, surfacing importers outside the diff (callers to check), sibling files in changed folders, project rule/release-bar files in `<base>`, untouched test hints, runtime import cycles touching changed files, and newly added dependencies.
- **Replaces 3 identical cheapest-model file-order passes with 3 specialized hunting lenses:** (1) *Logic & Diff*, (2) *Callers, Contracts & Siblings*, and (3) *Security, Concurrency, Rules & Tests* (including hollow/mock-heavy tests), fed by `diff_context.py` and using the same model by default.
- **Replaces double-drop filtering (Step 4 self-verify + Step 6 refuter) with one independent verifier pass and mechanically checked `REFUTE`:** `check_review.py` now supports `Refuted` with a required `REFUTE <path>:<line>: <code that disproves it>` citation (`NO DISPROOF` / `BAD REFUTE` on failure), stopping real bugs from being dropped on hand-wavy judgments.
- **Supports both blocking and reactive-wakeup hosts** and tightens untrusted PR/issue text rules.

**Measured:** not yet run by a model (Claude CLI returned 403 `oauth_not_allowed_for_organization` during the dev benchmark attempt). 32 checker/context unit tests and 32 fixture proofs pass; `--suite fresh3` remains held out.

## review-receipts 1.1.2

- **The report has one Question section, for at most one question,** matching step 5's "keep at most one Question outcome". Before, the template had a plural "Questions" list.
- **An Unsure finding from the fresh agent is kept** unless the unchecked part is the outside fact the finding depends on, and what couldn't be checked goes under Not checked. Before, the text said only when to drop one.
- **Every checker message is explained** in step 4's table: `BAD LINE`, `NO REASON`, `NO OUTCOME`, `NO EVIDENCE`, `NO CITATION` and `NO CANDIDATE` were missing.

**Measured:** not run by a model. These resolve contradictions and gaps in the text without adding a rule. The checker's tests pass.

## review-receipts 1.1.1

- **Easier to follow.** `SKILL.md` and its references were rewritten for clarity: "Scale the effort" now comes before the steps that use it, the checker's messages are a table, and *pass*, *suspicion* and *candidate* are defined. No rule was added, dropped or changed.
- **`check_review.py` is reorganised** into smaller functions, with identical output.

**Measured:** identical checker output across 74 runs on two Python versions, 29 tests, and one run of the 32 test changes on Haiku with the new text: 33 of 33 planted problems, no false alarms, and the right merge advice on 27 of 31, in line with 1.1.0's last two Haiku runs (26 and 27).

## review-receipts 1.1.0

- Code from the change runs only in a throwaway copy inside a temp directory, with `HOME` and every path it uses pointed there. Anything that deletes or moves files and can't be confined that way is traced instead of run.
- A fresh subagent tries to refute every finding before the report is written.
- The verification rules moved into `SKILL.md`. They require a real path to the code, a search before claiming something is missing, and outside facts to be checked or dropped.
- Reports keep at most one question, list a pre-existing bug only if it would be a Must fix were it new, and count minor points without describing them.
- The description says what the skill does rather than promising results.

**Measured:** on 35 fresh PRs against 1.0.0, Claude Opus judged 3% of Sonnet's findings false alarms, down from 13%, and 16% of Haiku's, down from 17%. Haiku reported half as many findings but found 19 of 88 known defects, against 30. A corrected answer key later gave 20 of 68 against 32 on Haiku, and about the same number for both versions on Sonnet. See [the results](evals/review-receipts/RESULTS.md#second-fresh-test).

## review-receipts 1.0.0

First release. See [its page](docs/skills/review-receipts.md) for how it works and how it scored.
