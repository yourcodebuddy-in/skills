# Unit Economics, Bidding, Consolidation, Scaling & Experiment Statistics

Reference for contribution margin, VAT/GST stripping, dual break-even ROAS, POAS, cohort CAC payback, learning-phase consolidation, Poisson stop-loss, LMDI/Kitagawa variance bridges, cannibalization, conversion lag, scaling gates, SRE burn-rate guardrails, seasonality, and experiment statistics. Formulas match `scripts/ads.py` (`math` and `audit-csv`).

---

## 1. VAT/GST Contribution Margin, Non-Refundable Fees & Dual ROAS

In the UK (20% VAT), EU (17%–27%, avg 21.9%), and AU (10% GST), storefront prices are tax-inclusive. Pixels passing tax-inclusive pre-return revenue inflate platform ROAS by `1 + tau` (+10%–27%) before returns (+30%–45%+ combined).

### 1.1 Exact Equations

1. **Tax Stripping — Divide by `(1 + tau)`, NEVER multiply by `(1 - tau)`:**
   - `R_net_item = R_gross_item / (1 + tau)`, `S_cust_net = S_cust_gross / (1 + tau)`, `C_gross = R_gross_item + S_cust_gross`.
   - Proof: £120 UK item (20% VAT) → `120 / 1.20 = £100` (embedded VAT = `1/6`; AU GST = `1/11`). Multiplying by `0.80` yields £96 (400 bps error).
2. **Sunk Return Costs & Non-Refundable Payment Fees:** Outbound shipping (`c_ship_out`), reverse logistics (`r_ret * c_ret_ops`), and **non-refundable Stripe/Shopify payment fees assessed on tax-inclusive `C_gross`** (`f_pay * C_gross + c_pay_fix`) survive returns. EU Directive 2011/83/EU Art. 13(1) also requires refunding cheapest standard outbound shipping on 14-day withdrawal.
3. **Realized Revenue, Variable Cost & Contribution Margin:**
   - `R_realized = ((R_gross_item + S_cust_gross) / (1 + tau)) * (1 - r_ret)`
   - `VC_total = COGS*(1 - r_ret*rho_resell) + c_ship_out + r_ret*c_ret_ops + (f_pay*C_gross + c_pay_fix) + (c_sup + r_ret*c_sup_ret)`
   - `CM_$ = R_realized - VC_total`, `CM%_net = CM_$ / R_realized`
4. **Dual Break-Even ROAS & Universal POAS Floor:**
   - `BE_ROAS_net = R_realized / CM_$ = 1 / CM%_net` (never `1 / Gross Margin`)
   - `BE_ROAS_platform = R_gross_item / CM_$` (use `C_gross / CM_$` if pixel includes shipping+tax)
   - `Max_CPA_BE = CM_$`, `Max_CPA_target = CM_$ - m_target * R_realized`
   - **`POAS = CM_$ / CPA = ROAS_net * CM%_net` — universal break-even floor `1.00x`** across all SKUs and tax regimes.

### 1.2 5-Market Verification (`net item 100`, `net ship 5`, `COGS 38`, `r_ret 18%`, `rho 80%`, `ship 6.50`, `rev ops 10`, `sup 2.50+4/ret`, `m_target 15%`)

| Market | Tax | Card Fee | Gross | `CM_$` (`CM%_net`) | Naive BE | `BE_ROAS_net` | `BE_ROAS_platform` | Target Plat |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **AU** | 10% | `1.65%+0.30` | `110` | `39.85` (`46.3%`) | `1.81x` | `2.16x` | **`2.76x`** | `4.08x` |
| **DE** | 19% | `1.50%+0.25` | `119` | `39.93` (`46.4%`) | `1.70x` | `2.16x` | **`2.98x`** | `4.41x` |
| **UK** | 20% | `2.00%+0.25` | `120` | `39.28` (`45.6%`) | `1.71x` | `2.19x` | **`3.05x`** | `4.55x` |
| **NL/ES** | 21% | `1.50%+0.25` | `121` | `39.90` (`46.3%`) | `1.68x` | `2.16x` | **`3.03x`** | `4.48x` |
| **HU** | 27% | `1.50%+0.25` | `127` | `39.80` (`46.2%`) | `1.63x` | `2.16x` | **`3.19x`** | `4.72x` |

- **UK 3.00x Mirage:** Card fee on £126 gross is £2.77 (`3.22%` of £86.10 realized rev). At `3.00x` platform ROAS (£40 CPA), `POAS = 0.982x`, losing **`-£0.72/order`** while naive math claims `1.71x` BE. Naive BE moves backward (`1.81x -> 1.63x`) as VAT rises.
- **Edge Cases:** Non-VAT-registered fee tax leakage, COD/dup fires pre-settlement, SKU margin mix (bid POAS/SKU), asymmetric shipping refunds, cross-border FX surcharges (+1.5%–3.65%).

### 1.3 Denominator Standard: Working Media vs Total Marketing Spend

Always state both denominators explicitly—never blur `S_media` with `S_loaded = S_media + creative + agency + software + acq_labor`:
- **Working Media:** `MER = R_realized_total / S_media`, `aMER_media = R_realized_new / S_media`, `nCAC_media = S_media / N_new`.
- **Total Marketing Spend:** `MER_loaded = R_realized_total / S_loaded`, `aMER_loaded = R_realized_new / S_loaded`, `nCAC_loaded = S_loaded / N_new`.
- Media-only spend understates acquisition cost ~30%–50%; check First-Order `POAS_loaded` so repeat-order Blended POAS cannot mask first-order cash burn.

---

## 2. Cumulative Monthly Cohort Gross-Profit CAC Payback

**Explicitly ban:**
1. **Naive `CAC / (MRR * GM)`** without an explicit zero-churn caveat (understates payback by 50%+ under real churn).
2. **Flawed Discounted Payback `CAC / (GP_0 * R_annual)`** (`R_annual = (1 - c_m)^12`): overstates short paybacks by +77% to +124%, understates near LTV asymptote, and lies with a finite number on permanently underwater cohorts.

Walk cumulative cohort GP `CumGP_k = sum_{t=1..k} S(t) * GP_t` to the first month `k` where `CumGP_k >= CAC`:
- **Empirical Non-Stationary Cohort:** `T_exact = (k - 1) + (CAC - CumGP_{k-1}) / (S(k) * GP_k)`
- **Stationary Monthly Churn `c_m` (`S(t) = (1 - c_m)^(t-1)`):** `T_geom = ln(1 - CAC*c_m / GP_0) / ln(1 - c_m)` — finite **iff `CAC < LTV_inf = GP_0 / c_m`**, else **`INFINITE (UNDERWATER)`**.

| `CAC` (`GP_0=$25`, `c_m=8%`, `LTV_inf=$312.50`) | Naive | Flawed `CAC/(GP_0*R_ann)` | Exact `T_exact` (`T_geom`) | Defect |
| ---: | ---: | ---: | ---: | --- |
| `$120` | `4.80` | `13.06` | **`5.82`** (`5.81`) | Flawed `+124%` |
| `$200` | `8.00` | `21.76` | **`12.26`** (`12.25`) | Flawed `+77%` |
| `$305` | `12.20` | `33.18` | **`44.74`** (`44.73`) | Flawed `-26%` |
| `$325` | `13.00` | `35.36` | **`INFINITE`** | Solvency blindness |

Front-loaded churn (`CAC $150`, `GP_1 $35`, `S(2)=65% -> S(12)=24%`): `T_exact = 9.14 mos` vs Naive `4.29` (-53%) vs Flawed `17.86` (+95%). Check negative Month-1 GP (onboarding/hardware COGS), channel-level payback splits, and B2B NRR > 100%.

---

## 3. Learning Consolidation, Ad-Count Ceiling & Poisson Stop-Loss

### 3.1 Consolidation & Creative Ceilings

- **Meta / TikTok:** **50 conv / 7d** per ad set / ad group → `B_daily_min = (50 / 7) * tCPA ≈ 7.14 * tCPA/day`. Meta Shops exception: `17 web + 5 Meta purchases`. Meta publishes **no official `%` budget-reset rule** (`<=20%` every 3–4d is a practitioner guardrail); TikTok post-learning edits `<=50%` waiting `>=2d`. Meta Page active caps: `250 (<$100K/mo)`, `1,000 (<$1M)`, `5,000 (<$10M)`, `20,000 ($10M+)`.
- **Google Smart Bidding:** Hard minimums: `0` Search/Display/PMax `tCPA`/`Max Conv` & new Display `tROAS`; `>=15/30d` Search/Shopping/existing Display `tROAS` (practitioner stability: `>=15/30d` / eval `>=30/30d` `tCPA`, `>=50/30d` `tROAS`); `>=50/35d` (`>=10/7d`) Demand Gen; `>=300/30d` App `tROAS`. Learning caps at **7 days** and does **not** reset on budget/target edits.
- **Capacity Formulas:**
  - `K_max_weekly = floor((B_daily * 7) / (50 * tCPA))`, `K_max_monthly = floor((B_daily * 30.4) / (N_month * tCPA))`
  - **Ad-Count Ceiling:** `A_max_gross = floor((B_daily * 14) / (2 * TCPL))` (gross capacity, NOT a single-ad-set quota); dedicated testing pool `A_max_test = floor((theta_test * B_daily * 14) / (m_eval * TCPL))` (`theta_test = 15%–30%`).

### 3.2 Poisson Zero-Conv & Generalized `k`-Conv Stop-Loss (`m = Spend / tCPA`)

Replace hardcoded `$20`/`$50` cutoffs with currency-agnostic target-CPA multiples:
- **Zero-Conv FN Risk (`P(K = 0) = e^(-m)`):** **`1x = 36.79%`** (never kill) · **`2x = 13.53%`** (screen w/ weak Hook/CTR) · **`3x = 4.98%`** (canonical cutoff; exact `alpha=0.05` is `2.9957x`) · **`4x = 1.83%`** (head terms).
- **Generalized `k`-Conv Chi-Square Cutoff:** `m_crit(k, alpha) = 0.5 * chi2_{1-alpha, 2*(k+1)}`
  - `k=0: 3.00x` (`5%` FN) / `2.30x` (`10%`) · `k=1: 4.74x` / `3.89x` · `k=2: 6.30x` / `5.32x` · `k=3: 7.75x` / `6.68x` · `k=5: 10.51x` / `9.27x`.
- **Maturity & Distributional Guards:**
  1. **Conversion Lag (`F(tau) < 1`):** `P(K_obs=0) = e^(-m*F(tau))`. At 60% maturity, `3x` has `16.53%` FN → scale to **`m_adj = 3 / F(tau)`** (`5.0x`) or wait.
  2. **Overdispersion (NegBin):** `(1 + m/r)^(-r)` raises FN (`16.0%` at `3x` for `r=2`).
  3. **High-CVR Lead Forms (Binomial):** `(1 - p)^(m/p)` gives `3.17%` at `3x` for `25%` CVR.
  4. **Heavy-Tailed AOV:** `Var(Rev)` scales by `1 + CV_AOV^2` (`5x` conversions needed at `CV_AOV = 2.0`).

---

## 4. Variance Bridges, Cannibalization, Lag, Scaling, Burn-Rate & Seasonality

1. **Guarded LMDI I Bridge (`CPA = CPM / (1000*CTR*CVR)`, `ROAS = CVR*AOV / CPC`):**
   - `L(a,b) = (b - a) / ln(b / a)` (2nd-order Taylor `(a+b)/2 - (b-a)^2/(6*(a+b))` when `|b-a|/a < 1e-6`; `1e-10` zero floor).
   - `Delta_CPM = L*ln(CPM_1/CPM_0)`, `Delta_CTR = -L*ln(CTR_1/CTR_0)`, `Delta_CVR = -L*ln(CVR_1/CVR_0)`.
   - **Mandatory Guard:** Suppress signed `%` shares whenever **`|Delta_CPA| / CPA_0 < 5%`** OR cancellation ratio `sum(|Delta_i|) / |Delta_CPA| > 2.5`; output currency deltas + gross-activity shares `|Delta_i| / sum(|Delta_j|)`.
2. **Denominator-Enforced Kitagawa (1955) Mix-vs-Rate:**
   - `R_1 - R_0 = sum_k w_bar_k*(r_{k,1} - r_{k,0}) [Rate] + sum_k r_bar_k*(w_{k,1} - w_{k,0}) [Mix]`.
   - **Denominator Rule:** **`w_k` = conversion weights for CPA (NEVER spend weights!)**; spend weights for ROAS and Yield (`1000/CPA`). Auto-flag Simpson's Paradox when `sign(total) != sign(Rate)` after verifying no SRM/tracking break and pre-exposure stratifier.
3. **Keyword Cannibalization Overlap Cost:**
   - `Overlap_Cost = Cost_worse * (1 - CPA_better / CPA_worse)`.
   - **3 Caveats:** (a) Break-even substitution floor **`theta_BE = (CM - CPA_worse) / (CM - CPA_better)`** (negating destroys profit if `< theta_BE` transfers); (b) marginal CPA slippage on receiver; (c) Smart Bidding propensity selection bias.
4. **Chain-Ladder + Mack (1993/1999) SE + Mature-Weighted Baseline CPA:**
   - Link ratios `f(k) = sum_j C(j,k+1) / sum_j C(j,k)`, completion `p(k) = 1 / prod_{l=k..W-2} f(l)`, ultimate `U_hat(i) = C(i,a_i) / p(a_i)`.
   - **Mature-Weighted Baseline CPA:** `sum_i (S_i * p(a_i)) / sum_i C(i,a_i)` (unbiased, variance-stabilized vs raw lagged CPA).
   - Mack SE combines Process (`1/C_hat`) + Parameter (`1/sum C`) variance with tail extrapolation `min(sigma^4_{W-3}/sigma^2_{W-4}, sigma^2_{W-4}, sigma^2_{W-3})`. Suspend steady-state factors during promo calendar-diagonal compression.
5. **Marginal CPA, 7 Scaling Readiness Gates & Marginal MER Bands:**
   - `mCPA(S) = aCPA(S) / epsilon_S`. Contribution profit peaks strictly at **`mCPA = CM` (`mPOAS = 1.00x`)**, never `aCPA = CM`. Scale band: **Scale** `mPOAS >= 1.25x` (`mMER >= 1.25 * BE_ROAS_net`), **Hold/Optimize** `1.00x–1.24x`, **Cut/Reallocate** `<1.00x`.
   - **7 All-Of Scaling Gates:** (1) Layer-1 parity `<=2%`; (2) `mPOAS > 1.00x` & cohort payback within ceiling; (3) Out of `Learning Limited`; (4) No single creative `>60–70%` spend + `15–30%` test reserve; (5) `>=1–2` lag cycles (`>=14d`) settled; (6) Controlled step-size (`<=20%` Meta, `<=50%` TikTok, explicit Google targets, holdout if scaling `>50%/qtr`); (7) Inventory/3PL/sales/refund capacity confirmed.
6. **SRE 4-Tier `12:1` Burn-Rate Spend Guardrails (`w_allow = epsilon*B_month / (days_in_month*24h)`, default `epsilon = 0.05` = 5% monthly overspend error budget; BOTH Long & Short windows must breach, diurnal-normalized):**
   - **T1 (Page/Auto-Pause):** `14.4x` error-budget burn | `1h / 5m` | `2%` EB | `50h` exhaust — **zero-lag only** (spend runaway, CPC spike, 5xx, zero-tag-fire).
   - **T2 (Page/Cap):** `6.0x` error-budget burn | `6h / 30m` | `5%` EB | `120h` exhaust — **zero-lag only**.
   - **T3 (Slack):** `3.0x` error-budget burn | `24h / 2h` (CLI `math pacing` approximates via `6h` burn `>=3.0x` or `>=+15%` projected MTD variance) — lag-adjusted CPA/POAS.
   - **T4 (Ticket):** `1.0x` error-budget burn *(1× overspend error budget, NOT 1× normal pacing)* | `72h / 6h` (CLI `math pacing` approximates via `6h` burn `>=1.0x` or `>=5%` MTD variance) — lag-adjusted CPA/POAS.
7. **Google Seasonality Adjustments (`conversion_rate_modifier ∈ [0.1, 10.0]`):**
   - Strictly **1–7 day** sudden CVR shocks (fails `>14d`); Search/Shopping/Display/Demand Gen (`tCPA`/`tROAS`) & PMax/App.
   - **Post-BFCM Disaster:** `CPA_realized ≈ tCPA * (1 + m_set)^eta / (1 + m_true)`. Leaving `+50%` active into a `-25%` slump doubles CPA and halves ROAS.
   - **Broken Tracking:** NEVER use Seasonality Adjustments—apply **Data Exclusions** covering `>=90%` lag-adjusted clicks, wait `>=5d`, never delete (unsupported on Demand Gen/Hotel/Travel).

---

## 5. Statistical Tests for Paid-Media Experiments

1. **SRM Chi-Square Gate (Run FIRST):** `chi2 = sum((O_i - E_i)^2 / E_i)`, `df = k - 1`. **Invalid if `p < 0.001`** (`chi2 > 10.8276` df=1, `13.8155` df=2, `16.2662` df=3). Never downsample/reweight SRM; never treat multi-ad delivery in one ad set as randomized.
2. **Two-Proportion Pooled Z vs Fisher's Exact:** Use **Pooled Score Z** when all `E_ij >= 5` and `N >= 20` (**ban Unpooled Wald** — `35.95%` Type I error on 900/100 @ 1%). Switch to **Fisher's Exact** whenever any **`E_ij < 5`** (or `N < 20`). Power via Fleiss + Casagrande–Pike–Smith; use cluster-robust SEs if randomization ≠ analysis unit.
3. **Multiplicity (`FWER = 1 - (1 - alpha)^m`):** **Holm–Bonferroni** step-down (`p_(i) <= alpha / (m - i + 1)`) for confirmatory FWER decisions; **Benjamini–Hochberg** monotonic `q`-values (`min_{j>=i} min((m/j)*p_(j), 1)`) for creative/keyword screening (BY under negative dependence).
4. **Sequential Peeking — Haybittle–Peto:** Interim stops require **`p <= 0.001` (`|Z| >= 3.2905`)**; final scheduled read uses **`|Z| >= 1.96` (`p <= 0.05`)** (`1.97` for exact `5.00%` at `K=5`). Enforce a `7–14d` full-week floor.
5. **Odd/Even Split-Half Dayparting/Geo Stability & Empirical Bayes Shrinkage:** Split `>=8–12` mature weeks into alternating odd vs even calendar weeks. Keep flat `0%` modifiers unless **`r >= 0.50` (`R_SB = 2r/(1+r) >= 0.67`)**, `p < 0.05`, AND top-quartile OOS retention `>= 50%`. If passed, shrink via Beta–Binomial EB `p_hat_EB = (k_i + alpha_0)/(n_i + M_0)`, `Bid_Mod_i = p_hat_EB/mu_0 - 1` (remember Google `tROAS`/`Max Conv`/`Max Conv Value` ignore geo/schedule `%` modifiers).
