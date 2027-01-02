# Creative Systems, Fatigue Forensics, Platform Specs & Landing Page QA

Reference for creative-as-targeting, 4-Lane ABO/CBO testing, Offer vs Creative triage, 5-stage metric trees, non-overlapping CPM-adjusted fatigue, 2026–2027 platform ad specs and `1080×1920` safe zones, auto-mutation lockouts, synthetic-media/C2PA rules, and post-click QA.

---

## 1. Creative-as-Targeting, Testing & the 4-Lane ABO/CBO Rule

- **Retrieval-First Delivery:** Under Meta Andromeda MoE (Oct 28, 2026), creative diversity drives candidate retrieval. Ads Manager shows a directional `Creative diversity` rating; claims of an official `"60% similarity cutoff"` or `"Entity ID"` throttling are **unverified shorthand**. Retain CRM/intent lists for narrow ABM and explicit ICP opening hooks inside Special Ad Categories.
- **Concept vs Iteration Testing:** *Concept (Priority 1)* varies buyer angle, persona, offer, messenger, narrative arc, or format to unlock new retrieval clusters. *Iteration (Priority 2, only after concept clears unit econ)* swaps one modular block (2–3s hook → proof → CTA → ratio). Vendor telemetry (Motion 2026, directional) shows ~4%–9% hit rates across spend tiers (`Required Launches = Target Winners / Historical Hit Rate`).
- **4-Lane ABO/CBO Rule (Braun & Schwartz 2025, *JM* + Burtch et al. 2025, MSI 25-140):**
  - *Divergent Delivery Proof:* Platform A/B randomizes eligibility, not exposure, causing Simpson's Paradox reversals. Across 3,204 Meta Lift tests vs 181,890 advertiser A/B tests, feature SMDs `>0.20` hit **`0.16%`** in Lift vs **`5.07%`** Awareness A/B (`-65%` vs Conv) vs **`14.4%`** Conversion A/B (**90× Lift**) vs **`22.0%`** all A/B (only 3/181,890 held full guardrails).
  - **Lane 1A (Causal Creative Isolation):** Multi-Cell Conversion Lift OR Awareness ABO with identical targeting/budget/bids, **single manual placement** (Advantage+ Placements OFF), and frequency cap.
  - **Lane 1B (Fixed-Budget Conversion ABO):** 1 concept/ad set, equal budgets, identical audience, **Ad Set Budget Sharing OFF**. **Label:** *"Measures combined creative × targeting performance under equal spend; not causal outside Meta."* Ring-fence `15%–30%` spend; `2× tCPA/d`; **hold `>=7d` AND `>=1` lag cycle before judging**; kill at **maturity-adjusted `m_adj = 3 / F(tau)`** (`>=3× tCPA` with 0 conv only when mature, verified via `math poisson`); evaluate Day-10 cut strictly on settled/lag-adjusted CPA (`CPA_adj >= 1.5× tCPA` + `math poisson`); graduate ONLY at `>=10–15` mature click-through conversions at **`<= target CPA` (or `POAS >= target`) and `1dv <= 30%`**.
  - **Lane 2 (Non-Experimental CBO / Advantage+ Sales Graduation):** Duplicate winning **Post ID (`object_story_id`)** into consolidated CBO / Advantage+ Sales (legacy ASC) (`>=7.14 × tCPA/d` per ad set; 3–5 diverse proven concepts). **Never report CBO spend share as an A/B readout.**
  - **Power Check:** 95% CI / 80% power (`n ≈ 16*p*(1-p)/(p*MDE)^2`) needs `19,600` visits (`392` conv)/arm for 20% lift on 2% CVR; where unfunded, use pre-committed Lane 1B gates.

---

## 2. Offer Engineering vs Creative Iteration

- **3-Condition Escalation Rule:** Escalate from creative iteration to Offer Engineering when ALL three hold: (1) `>=3–5` distinct concepts clear Hook, Hold, and Outbound CTR (`>=1.0%–1.5%+`); (2) **LPV / Outbound Clicks `>= 80%`** (in EEA/UK prior-opt-in GDPR stores, evaluate **consent-adjusted `LPVR_adj = LPVR / Consent_Accept_Rate >= 80%`**); (3) **LP CVR stays depressed across every angle** (or Q4 `+35%–50%` CPM shocks).
- **Contribution-First Offer Proof (Corrected Unit COGS):** On 1,000 LPVs (`$1,500` spend, `$80` AOV, `$24` fixed unit COGS, `~$9.56/order` shipping + card/payment fees): Baseline `-$339.00` (`$60` CPA); **20% Off** cuts CPA `-19%` (`$48.39`) yet worsens loss `-63%` (`-$551.40`); **90-Day Guarantee** improves to `-$54.88`; **Buy-2 Bundle + Free Ship `>$100`** (`$118` AOV, true `2 × $24 = $48` unit COGS) is the sole winner at **`+$89.76`** (never keep flat baseline COGS% on bundles).
- **Levers:** Free Shipping anchored to **Median Order Value** (`Median + Ship / GM`, `15%–35%` lift zone, beside ATC — `27%` miss header-only banners); Risk Reversal beneath CTA audited post-refund-window; judge subscription trials on paid conversion minus refunds; B2B close rate on **held** demos + instant calendar (`2–3d` lookahead) + `<5m` SLA (`21%` vs `2.3%` `>24h`).

---

## 3. 5-Stage Metric Tree & Non-Overlapping CPM-Adjusted Fatigue

### 3.1 5-Stage Account-Relative Metric Tree (vs Own Objective/Placement/Duration Median)

| Stage | Formula | Floor / Signal | Action |
| --- | --- | --- | --- |
| **1. Hook** | Meta `3s Plays / Impr`; TikTok `2s Views / Impr` *(not comparable)* | Meta `>=25–30%` (`<20%` weak); TikTok `>=25%` (`40%+` elite) | Strong Hold + Weak Hook → freeze body, swap 3–5 hooks. |
| **2. Hold** | Meta `ThruPlay / 3s` (`total_video_consumption_rate` retired Nov 2026); TikTok `6s / 2s` *(6s triggers on `>=6s` watch OR `>=1` engagement)* | Compare strictly within **duration band** (`p25`/`p50`) | High Hook + Low Hold = clickbait/slow pacing → 2–3s cuts. |
| **3. Relevance** | `Outbound CTR = Outbound Clicks / Impr` vs `CTR (All)` | Meta outbound `~1.0%`; wide All-vs-Outbound gap = clickbait | Add proof/CTA or escalate to Offer Engineering. |
| **4. Connect** | `LPV Rate = (Landing Page Views / Outbound Clicks) × 100` *(in EEA/UK prior-opt-in GDPR, use `LPVR_adj = LPVR / Consent_Accept_Rate`)* | Warn **`< 80%`**; severe **`< 65%–70%`** | Fix WebView LCP, redirects, Pixel/cookie block, AN bleed first. |
| **5. Post-Click** | `LP CVR = Conv / LPV` (`LPV -> ATC -> IC -> Purchase/SQL`) | Never divide by Link Clicks | Low `LPV->ATC` = scent break; high `ATC` + low Purchase = fees/OOS. |

- **Post-Mar 2026 Meta Attribution Guard:** Default is `7d click + 1d engage-through + 1d view`. **`1-day view > 30%`** flags organic/email poaching—judge on **7-day click** reconciled to `MER`/`aMER`.

### 3.2 Non-Overlapping CPM-Adjusted Fatigue + 12 Confounders

Skip overlapping 3d-vs-14d windows and Meta's late native status (`>=2×` CPA; absent on ASC/DPA):
1. **Disjoint Weekday-Matched Windows:** Current 7d `C = [t-6, t]` (excl. partial today) vs Ad's Own Peak 7d `P` (`P ∩ C = ∅`).
2. **Inflation & Deflation:** `I_acct = CPM_acct_C / CPM_acct_P` (non-fatigued prospecting peers); `Delta_CPM_excess = (CPM_ad_C/CPM_ad_P - 1) - (I_acct - 1)`; `CPA_adj_C = CPA_C / I_acct`.
3. **Log-Additive Partition** (compute `%` shares only if `|ln(CPA_C/CPA_P)| >= 0.05`):
   `ln(CPA_C/CPA_P) = ln(I_acct) [Auction] + (ln((CPM_ad_C/CPM_ad_P)/I_acct) - ln(CTR_C/CTR_P)) [Creative] + (-ln(LPVR_C/LPVR_P) - ln(CVR_C/CVR_P)) [Post-Click]`.
4. **4-Gate Fatigue Trigger (ALL 4):** (a) 7d prospecting Freq `>2.2–2.5` (act `>3.0–3.5`) AND **Differential FTIR** `(CumReach_t - CumReach_{t-1})/DailyImpr_t < 50%` (`<40%` act); (b) Hook `-15%` OR Outbound CTR `-20%` vs `P`; (c) `Delta_CPM_excess > 0` AND `CPA_adj_C >= +20%` while siblings hold; (d) **Swap Test** (new concept restores CPA = fatigue; new concept also fails + global FTIR drop = **audience exhaustion**).
5. **12 Confounders:** (1) Q4/macro CPM shock; (2) Tracking/CAPI/EMQ `<6.0`; (3) Edit/budget reset; (4) Placement/AN/Pangle bleed; (5) LP speed/redirect (`LPVR<80%`); (6) OOS SKU/full calendar; (7) Promo end/rival undercut; (8) Audience overlap/missing buyer exclusion; (9) Auto-enhancement drift; (10) Attribution/1dv shift; (11) Domain/cookie interstitial; (12) Comment toxicity (`>0.2%–0.3%` hides/reports).

---

## 4. Exact 2026–2027 Platform Ad Specs, RSA Pinning & `1080×1920` Safe Zones

### 4.1 Platform Copy & Asset Limits (`scripts/ads.py lint-copy`)

| Platform | Hard Caps | Truncation / Gates | Critical Gotchas |
| --- | --- | --- | --- |
| **Google RSA** | H **30** (3–15), D **90** (2–4), Paths **2×15**, URL `2,048`; Sitelink `25`+`2×35`; Callout `25` | Front-load first **15** chars; safe `27–28` | **CJK-only** double-width = 2 chars (Arabic/Hebrew/Thai = 1). Max 3 RSAs/ad group. DKI checks `default`. |
| **Google PMax** | H **30** (3–15, **`>=1 <=15`**), Long H **90**, D **90** (**`>=1 <=60`**), Biz **25**, Paths `2×15` | Center 80% safe area | `<=20` imgs, `<=5` logos (`<=5,120 KB`); video **`>=10s`** (missing video → auto-slideshows). |
| **Demand Gen** | H **40** (1–5, **`>=1 <=30`** Display gate!), D **90**, Long H **90**, Biz **25** | Carousel H **40** (no GMC feed) | **Logo `1:1` `<=150 KB`**. Video `>=5s`, **`<10s` blocked from YT In-Stream**. `9:16` `1080×1920`. |
| **YT / Shorts** | In-Stream/Bumper H `<=15`, CTA `<=10`; Shorts H **40** (DV360 `30`), D **90** | Shorts 3s CTA reveal; plays 60s | Bumper **5–6s**. Shorts ABCD: **Connection → Attention → Branding → Direction**. |
| **Meta** | API: Primary `1,024`, H `255` *(UI truncates)* | **Reels:** FB **40**, IG **44**; **Feed/Stories:** Primary **125**, FB H **27**, IG/Stories H **40** | **Shortest-Placement:** hook in first **40 chars**. Feed `4:5`, Carousel `1:1`. FB Stories `<=120s`. |
| **LinkedIn** | Intro `600–3,000`, H `200`, LAN D `300`; Carousel H `45` (`30` no link); LGF H `60`/D `160` | Intro **150**, H **70**; **TLA cuts at 3 lines** (~150 chars; blank lines count) | Img `<=5 MB` (`4:5` mobile-only). TLA uneditable; full last name required; DMA authors ineligible. |
| **TikTok** | Display Name **2–20** (`10` CJK); Caption **`<=100`** (`50` CJK) | `<=100` In-Feed & TopView | **No URLs/`@`/`#` in std In-Feed** (Spark allows). Sound required; `5–60s` (`9–15s` best). |
| **Reddit** | Feed H **300** (Conversation/multi-placement safe cap **`100`**; Max `>=5` at `<=50`), URL `268`, Display URL `100`, Free-Form `40,000`, Caption `50` | Mobile H **`<=80`**; bottom `20%` clear | `4:3` `1440×1080`; no ProRes. **Free-Form:** omitting manual **`400×300`** thumb hides all media! |

- **RSA Ad Strength vs CVR:** Pre-serve completeness score (`r = -0.02` vs QS; not an auction input). Higher Ad Strength wins impressions (`63%`) but often loses CVR (`45.1%`) when unpinned ads lose qualification. Use **Partial Pinning** (`>=3` variants/slot preserves `Excellent`; avoid Full Pinning's `2.4×` CPA penalty). Legacy `"Low/Good/Best"` labels retired Sept 2026—judge on asset clicks/cost/conv and Ad Variations.

### 4.2 Exact `1080×1920` Safe Zones (Debunk `y = 420..1500` Folklore)

| Template | Top / Bottom | Left / Right | Clear Coordinates (`1080×1920`) | Net % | UI Quirk |
| --- | --- | --- | --- | ---: | --- |
| **Meta Std** | `269` / `672` | `65` / `65` + **`227×768`** lower-right | `x:65..1015, y:269..1248` *(minus `x:853..1015, y:1152..1248`)* | `44.1%` | `y=420..1500` puts `252 px` behind CTA! |
| **Meta Discl.** | `269` / `768` | `65` / `65` + `227×768` corner | `x:65..1015, y:269..1152` | `40.5%` | Keep text `<= y=1152`. |
| **YT Shorts** | `288` / `672` | `48` / `192` | `x:48..888, y:288..1248` | `38.9%` | Right rail `~3×` Meta. |
| **TikTok** | `240` / `660` (**`1,014`** w/ Anchor!) | `120` / `120` (`y<=840`), `300` (`y>840`) | Upper `x:120..960`; Lower `x:120..780` | `37.7%` | **Anchor/Product Link:** nothing below **`y = 906`**! |
| **Universal Rect** | `288` / `672` | `120` / `300` | **`x:120..780, y:288..1248`** (`660×960`) | `30.6%` | Safe midpoint `x=450`. **Left-align from `x = 120`.** |

---

## 5. Auto-Mutation Lockouts, Synthetic-Media Traps & Post-Click QA

- **Meta 4-Layer Lockout (No delivery penalty; 100% advertiser liability):** Duplicating ads/swapping media re-enables toggles (`contextual_multi_ads`, Oct 28 2026 `Product Browsing`, v27 `product_extensions`). Lock: (1) Ad Setup → Enhancements; (2) **`Advanced preview → Advantage+ creative tab`**; (3) Account Settings → disable `Test new creative features` & `Enable Automatic Adjustments`; (4) MAPI (`standard_enhancements` retired v22+): explicit `enroll_status: "OPT_OUT"` per key in `degrees_of_freedom_spec.creative_features_spec` (`action_metadata: {"type":"MANUAL"}` for v27 `product_extensions`; music lives in `asset_feed_spec`), then **GET read-back + `/previews`** + 48h audit.
- **Google Lockouts:** (1) Disable AI Max `Text customization` & PMax Asset Optimization (ACA migrated Sept 2026); (2) Disable **FUE** (bypasses pinned RSAs) or lock via Page Feed/Exclusions; (3) **Dec 4, 2026 PMax `GENERATE_IMAGE_EXTRACTION`** defaults `OPTED_IN` ignoring account Dynamic Images—opt out per campaign & disable Video Resizing/Auto-Voiceover; (4) **Demand Gen 7-field API reset & `target_content_network` lock:** partial `ad_group_ad_asset_automation_settings[]` mutates overwrite the whole array back to `OPTED_IN`—always send all 7; AND `network_settings.target_content_network` locked `true` Dec 1, 2026 (sending `false` is deprecated/errors—control Display opt-out strictly via ad-group `channel_controls`); (5) **UI-only Account-Level Automated Assets:** Dynamic Callouts serve in RSA headlines despite API opt-out, and Automated Promotions auto-enrolled Oct 12, 2026—disable in UI (`Assets → Associations → Account-level automated assets → Advanced settings`) or pin H1–H3.
- **Synthetic Media & C2PA NLE Accidental-Badge Trap:** Perceived realism (synthetic humans/voices/scenes), not assistive editing, triggers disclosures (see [policy-compliance-safety.md](policy-compliance-safety.md)). **C2PA Trap:** NLE generative features (Generative Extend/Fill) embed C2PA credentials that Meta (June 1, 2026+) and TikTok read to apply **irreversible AI badges to real footage**. Explicit `"AI-generated"` labels cut trust ~45% and CTR ~31.5%, and human video beats generative (+14% Creative / +17% Equity). Use AI for backgrounds around real product photography, hook prototypes, and dubbing; use real humans for testimonials and regulated verticals.
- **5 Scent-Trail Rules (`375–390 px` mobile fold):** (1) Verbatim H1 hook/query match; (2) Hero visual match; (3) Immediate price/offer/shipping parity; (4) Mirrored CTA (`>=44 px`), stripped top nav; (5) Proximate proof & guarantee beside CTA.
- **CrUX Mobile p75 & 4-Rung Friction Ladder:** 28d mobile p75 **`LCP <= 2.5s`**, **`INP <= 200ms`**, **`CLS <= 0.1`**, `TTFB <= 800ms`, static HTML `<200 KB` (`scan-lp` flags `>600 KB`) and critical initial rendered transfer `<600 KB` (browser/Lighthouse), hero `fetchpriority="high"` (4.2s vs 2.2s WebView LCP inflates Meta CPA ~47%). **"Social amnesia" ladder:** (1) 2-field autofill → free guides only; (2) Hardened Instant Form ("Higher Intent", work email, 1–3 non-autofill questions, OTP if spam `>15%`, CAPI CRM); (3) Multi-step LP (2–3 breadcrumb steps, PII last) + instant calendar; (4) Pre-sell/eligibility page (`$50K+` ACV). Advertorial break-even handoff CTR: `(LPVR_pdp/LPVR_adv)*(CVR_cold/CVR_warm)*(AOV_direct/AOV_adv)`.
- **`scan-lp` vs Browser Boundary:** `scripts/ads.py scan-lp` verifies HTTP status, HTTPS vs plain HTTP (`LP_INSECURE_HTTP`), server redirect click-ID/case survival (blocking non-public SSRF targets), TTFB, HTML size, multi-policy CSP headers/meta, static H1/H2/CTA/price scent, static `meta-refresh`/`location` redirects, inline tag/Consent Mode v2 checks, and `gtm.js` (`__paused`-aware). It **cannot** verify dynamic JS redirects, CSR/SPA hydration/OOS badges, `390×844` mobile occlusion, live `fbq.callMethod`/`sendBeacon`/form POSTs, Consent Mode runtime, or rendered LCP/CLS — log as `GAP:` unless a browser runs.
