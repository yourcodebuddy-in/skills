# Verification, Receipt Ledger Format, Clean-Trap Guards & Intervention Memory

Every audit, tracking check, diagnostic triage, or pre-launch review writes structured evidence to `<audit-dir>/ledger.txt`, validates it via `python3 -I -S -B <skill-dir>/scripts/ads.py check <audit-dir>`, and renders `<audit-dir>/REPORT.md` via `python3 -I -S -B <skill-dir>/scripts/ads.py report <audit-dir>`. Never invent a `/100` score, fabricate benchmarks, or promote an unverified guess to a `blocker`.

---

## 1. Binary Spend Readiness Gate, Signal STOP & Area Health

1. **Spend Readiness Gate (`DECISION`):**
   - **`BLOCKED`** — `>=1` proven `blocker` finding (Layer-1 tracking failure forcing `SIGNAL_STOP: YES`, policy/legal/suspension blocker, underwater unit econ, SRM-broken test, or unsafe mutation).
   - **`INSUFFICIENT_EVIDENCE`** — zero `blocker` findings AND `<50%` of material areas assessed (`NOT_ASSESSED` majority), OR data is statistically immature/underpowered (`"INSUFFICIENT DATA / DO NOT CHANGE YET"` is a complete, valid verdict).
   - **`READY`** — zero `blocker` findings AND `>=50%` of material areas assessed (non-blocking `NEEDS_WORK` items listed for prioritized optimization).
2. **Signal-Quality STOP (`SIGNAL_STOP: YES|NO`):** Set `YES` whenever Layer-1 telemetry is provably corrupted (double-counted purchases, missing primary or micro-conversion primary pollution, `CustomerConversionGoal.biddable = false`, redirect stripping `gclid`/`fbclid`, cross-layer HTML+GTM duplicate pixels, CSP blocking Meta POSTs, dead Shopify scripts, unvalidated button-click spam). While `YES`, do **not** compute waste-$ rankings or ROAS reallocations from broken numbers.
3. **Area Health (`AREA:`):** Standard areas: `Signal & Tracking`, `Policy & Billing`, `Structure & Waste`, `Bidding & Pacing`, `Audience, Query & Placement`, `Creative & Fatigue`, `Landing Page & Offer`, `Unit Economics & Incrementality`, `Compliance & Spend Safety`. Statuses: `READY` (clean or `low`/`info` only; never cites a `blocker`), `NEEDS_WORK` (`high`/`medium`, no `blocker`), `BLOCKED` (proven `blocker`), `NOT_ASSESSED` (outside artifacts; pair with `GAP:`), `INSUFFICIENT_EVIDENCE` (assessed surface is statistically immature/underpowered — e.g. Clean-Trap #3).

---

## 2. Severity Bar & Provenance Tags

| Severity | Definition | Ledger Rules |
| --- | --- | --- |
| `blocker` | Corrupted Layer-1 telemetry (`SIGNAL_STOP`), active spend destruction, illegal/suspension compliance breach, fatal unit-econ deficit, SRM failure (`p < 0.001`), or unsafe write. **Cannot use `INFERRED`.** | Observed `RECEIPT`, `IMPACT`, `FIX`, `VERIFY`; forces `DECISION: BLOCKED` and non-`READY` `AREA` |
| `high` | Material efficiency leak or governance defect without breaking tracking or halting serving (partner bleed, negative conflict, unflagged VAT ROAS inflation, mobile LCP `>4.0s`). | `RECEIPT`, `IMPACT`, `FIX`, `VERIFY` |
| `medium` | Structural, creative, or hygiene improvement (sub-50/wk sprawl, missing `utm_id`, suboptimal RSA pinning, missing `400×300` Reddit thumb). | `RECEIPT` (`IMPACT`, `FIX`, `VERIFY` recommended) |
| `low` | Minor cleanup (truncation warnings, naming hygiene). Never prioritize over `blocker`/`high`. | `RECEIPT` (`IMPACT`, `FIX`, `VERIFY` optional) |
| `info` | Verified clean controls (`gtm.js` `__paused` tags, healthy `sendBeacon`, Shopify Web Pixels sandbox, profitable high-freq retargeting). | `RECEIPT` (`IMPACT: N/A` optional) |

**Allowed `RECEIPT:` Provenance Tags:** `CSV` · `HTML` · `GTM` (`__paused`-aware) · `SCRIPT` (`ads.py` output) · `API` (read-only API) · `GA4` (GA4/BigQuery/DebugView) · `CRM` (Shopify/Stripe/ERP/CRM/PBX) · `HTTP` (live HTTP/redirect trace) · `LEGAL` (statutory/counsel record) · `INFERRED` (**forbidden on `blocker`**).

---

## 3. Exact `ledger.txt` Format & Checker Validation Rules

```text
MODE: audit
MODEL: ecom-dtc
TARGET: BrandX Store (Meta + Google Ads, 2026-10-01..2026-10-31)
SIGNAL_STOP: YES
DECISION: BLOCKED
SUMMARY: Spend readiness is BLOCKED on Meta purchase duplication (F-01) and a 301 redirect stripping gclid (F-02); repair Layer 1 before reallocating budget.

COVERAGE: Meta + Shopify 30d CSV | Reconciled 240 Shopify orders vs 452 Meta purchases via ads.py audit-csv and math | No Google SQR provided
COVERAGE: Landing page HTTP probe | Audited https://brandx.example/offer via ads.py scan-lp | Static HTTP/HTML only; no browser run

GAP: Browser runtime QA | Live fbq.callMethod, sendBeacon delivery, and 390x844 mobile occlusion unverified | Run Playwright in staging
GAP: Google Search Terms | Export not supplied | Request 90d SQR, Keywords, and Negative Lists

INTERVENTION: INT-001 | 2026-11-01 | Meta Advantage+ Sales (legacy ASC) | Add shared eventID on browser Purchase | End 1.88x duplication | 7d parity <=2% vs Shopify | HOLD_FOR_CHECK

AREA: Signal & Tracking | BLOCKED | Layer-1 blockers F-01 (0% CAPI dedup) and F-02 (301 strips gclid)
AREA: Unit Economics & Incrementality | BLOCKED | F-01 masks POAS 0.91x (-$3,264/mo) behind fake 3.39x ROAS
AREA: Landing Page & Offer | BLOCKED | Redirect strips click IDs (F-02); static HTML 1.1 MB (F-03)
AREA: Structure & Waste | NOT_ASSESSED | Halted by SIGNAL_STOP and missing Google SQR
AREA: Policy & Billing | READY | Zero disapprovals, valid billing, clean lint-copy receipt

FINDING: F-01 | blocker | Signal & Tracking | Meta browser Purchase omits eventID, causing 1.88x double-counting
RECEIPT: SCRIPT | ads.py audit-csv + math: 212 Pixel + 240 CAPI = 452 vs 240 Shopify orders (0% dedup; fake 3.39x vs true 1.80x < 2.08x BE)
IMPACT: -$3,264.00/mo hidden contribution loss (reported +$15,052.80 CM)
FIX: Pass matching deterministic eventID as 4th arg in fbq('track','Purchase',payload,{eventID}) matching CAPI event_id within 48h
VERIFY: Run 1 test order; verify 1 Deduplicated Purchase in Meta Test Events and 7d Ads Manager parity <=2% vs Shopify

FINDING: F-02 | blocker | Signal & Tracking | Apex 301 redirect drops gclid, fbclid, and utm_* parameters
RECEIPT: HTML | ads.py scan-lp: HTTP 301 https://brandx.example/offer?gclid=TeSt_1 -> https://www.brandx.example/offer
IMPACT: 100% click-ID attribution loss on apex ad URLs
FIX: Update Nginx redirect from $uri to $request_uri (return 301 https://www.brandx.example$request_uri;)
VERIFY: python3 -I -S -B <skill-dir>/scripts/ads.py scan-lp https://brandx.example/offer --summary

FINDING: F-03 | medium | Landing Page & Offer | Static mobile HTML document exceeds 600 KB budget
RECEIPT: HTML | ads.py scan-lp measured 1,120 KB static HTML on https://brandx.example/offer
IMPACT: Elevated WebView parse/bounce risk (rendered transfer & LPVR unverified without browser/Meta export)
FIX: Trim inlined script/JSON bloat to <200 KB static HTML (<600 KB critical rendered transfer) and defer third-party widgets until interaction
VERIFY: python3 -I -S -B <skill-dir>/scripts/ads.py scan-lp https://brandx.example/offer --summary
```

Enums: `MODE` (`audit|tracking|plan|creative|diagnose|experiment`), `MODEL` (`ecom-dtc|b2b-saas|local-service|mobile-app`), `SIGNAL_STOP` (`YES|NO`), `DECISION` (`READY|BLOCKED|INSUFFICIENT_EVIDENCE`), `AREA` (`<name> | <READY|NEEDS_WORK|BLOCKED|NOT_ASSESSED|INSUFFICIENT_EVIDENCE> | <reason>`), `FINDING` (`<id> | <blocker|high|medium|low|info> | <area> | <title>`) followed by `RECEIPT:`, `IMPACT:`, `FIX:`, `VERIFY:`. `INTERVENTION:` is optional.

### Deterministic Rules Enforced by `scripts/ads.py check`

| Error prefix | Rule & Fix |
| --- | --- |
| `SYNTHETIC SCORE` | Bans any `/100` score or overall letter grade across `SUMMARY`, `DECISION`, `AREA`, `FINDING`, `IMPACT`, `FIX`, and `RECEIPT`. Use Gate + Area Health only. |
| `BLOCKER UNPROVEN` / `BAD PROVENANCE` | Bans `INFERRED` (or missing/unrecognized provenance) on `blocker` findings and rejects unrecognized `RECEIPT:` provenance tags. Supply observed evidence or downgrade. |
| `NO RECEIPT` / `NO IMPACT` / `NO FIX` / `NO VERIFY` | Every `FINDING` requires `RECEIPT`; `blocker` and `high` findings also require `IMPACT`, `FIX`, and `VERIFY`. |
| `SIGNAL STOP VIOLATION` | Bidirectional: any tracking/measurement `blocker` (or sibling receipt JSON with `signal_stop: true`) forces `SIGNAL_STOP: YES`; `SIGNAL_STOP: YES` requires `>=1` tracking `blocker`, a `BLOCKED` tracking `AREA`, forbids `DECISION: READY`, and rejects non-deferred currency/ROAS waste `IMPACT` claims on non-tracking findings. |
| `RECEIPT MISMATCH` | Cross-validates `ledger.txt` against sibling `*.json` receipts (`audit.json`, `lp.json`, `copy.json`) in `<audit-dir>`; fails if sibling JSON contains `blocker` issues omitted from the ledger or cleared as `READY`. |
| `COVERAGE GATE` | Requires `COVERAGE:`, forbids `READY` on any area matching a `GAP:` prefix, and forbids all-`NOT_ASSESSED` ledgers. |
| `GATE MISMATCH` / `READY AREA CITES BLOCKER` / `CONTRADICTORY AREA` | Any `blocker` forces `DECISION: BLOCKED` and requires any area owning or citing it to be `BLOCKED`; rejects contradictory 4-column `gate`/`health` pairs; `<50%` assessed areas or immature/underpowered audits without blockers use `DECISION: INSUFFICIENT_EVIDENCE`; zero blockers + `>=50%` assessed areas → `DECISION: READY`. |
| `NO MODE` / `NO MODEL` / `BAD MODEL` / `NO SIGNAL_STOP` / `NO DECISION` / `DUP FINDING` | Missing required header, invalid enum, malformed line, or duplicate finding ID. |

---

## 4. Clean-Trap Guards (Valid Setups NOT to Flag)

1. **Profitable High-Frequency Retargeting with Rising `aMER`:** Never apply `"Freq > 3.0 = fatigue"` blindly. Retargeting at ~10% spend with `Freq = 7.8`, healthy CPA/ROAS, negative feedback `<0.2%`, and rising blended `aMER`/`MER` → `READY / DO NOT TOUCH`.
2. **Deliberate Brand Defense Against Active Conquesting:** Active Auction Insights rival overlap/top-of-page conquesting + holdout incremental CPA below target → `READY / DO NOT TOUCH`.
3. **Tier-1 Noisy 5-Day Zero-Conversion Dip:** High-ACV keyword with `10` clicks / `0` conv (`0.72× tCPA`, `34.9%` binomial noise, Fisher `p = 0.60`, immature lag) → `INSUFFICIENT_EVIDENCE` (`INSUFFICIENT DATA / DO NOT CHANGE YET`).
4. **DPO/Legal-Approved Advanced Consent Mode v2 (`gcs=G100`):** With explicit Legal sign-off, cookieless pings on `"Reject All"`, zero cookies, Meta CAPI halted on deny, 100% deduped Pixel+CAPI on consent, and SHA-256 hashed PII → `READY / DO NOT TOUCH`.
5. **Shopify Web Pixels Sandbox Emitting Zero `fbq`/`gtag` in Theme HTML:** Post-Aug 26, 2026 Shopify Extensibility runs inside Web Pixel sandboxes. When `web-pixels-manager` is present, log a `GAP` for live checkout checks—never false-flag `"missing pixel"`.
6. **Healthy `navigator.sendBeacon` & Compiled `gtm.js` `__paused` Tags:** Fast redirects show `sendBeacon` as `(canceled)` or hide it under DevTools `Fetch/XHR` (check under `All` + `Preserve log` + server/DebugView hits); compiled `gtm.js` retains paused tags as inert `"function": "__paused"` stubs—never report as live double-counting.

---

## 5. Intervention Memory Template (`ads-learnings.md`)

```markdown
## INT-<NNN> — <YYYY-MM-DD> | <Platform / Campaign / Ad Set>
- **Owner & Scope:** <who> | <entity IDs>
- **Change Made:** <before -> after; PAUSED staging / validate_only receipt if API>
- **Hypothesis & Target:** <expected causal direction on Tier-1/Tier-2 metric>
- **Baseline (Settled 14–28d):** <Spend, Conv, CPA/POAS, aMER, Maturity %>
- **Lag Maturity Window:** <e.g., 7d e-com / 14–28d B2B SQL>
- **Rollback Trigger:** <pre-committed stop rule; e.g., SRE Tier-2 burn or +25% mature CPA>
- **Checkpoints:**
  - **Day 3 (Zero-Lag Only):** Spend pacing, CPC, 5xx/LPVR, tag firing, disapprovals — *do NOT judge lagged CPA*.
  - **Day 7 (Leading):** Hook/Hold/CTR, query quality, spend share, lag-adjusted trajectory.
  - **Day 14 (First Settled Read):** Backend parity, mature CPA/POAS, Marginal CPA.
  - **Maturity-Gated Final Read (Day `T_lag + 7`):** Keep / Hold / Rollback verdict + receipt.
- **Outcome:** `KEEP` | `HOLD` | `ROLLBACK` — <1-sentence carry-forward lesson>
```
