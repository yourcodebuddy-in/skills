"""Zero-dependency stdlib unit economics, cohort payback, pacing & stats engine."""
from math import comb, erfc, exp, isfinite, lgamma, log, pi, sqrt, ceil
from decimal import Decimal, ROUND_HALF_UP

D = lambda v: v if isinstance(v, Decimal) else Decimal(str(v))
R = lambda v, p="0.01": float(v.quantize(Decimal(p), rounding=ROUND_HALF_UP))
r2, r3, r4 = lambda v: round(v, 2), lambda v: round(v, 3), lambda v: round(v, 4)


def norm_cdf(z): return 0.5 * erfc(-z / sqrt(2.0))
def norm_ppf(p):
  s = -1.0 if p < 0.5 else 1.0; t = sqrt(-2.0 * log(p if p < 0.5 else 1.0 - p))
  x = s * (t - (2.515517 + t * (0.802853 + 0.010328 * t)) / (1.0 + t * (1.432788 + t * (0.189269 + 0.001308 * t))))
  for _ in range(3): x -= (norm_cdf(x) - p) / (exp(-0.5 * x * x) / sqrt(2.0 * pi))
  return x
def gamma_q(a, x):
  if x <= 0: return 1.0
  gln = lgamma(a)
  if x < a + 1:
    ap, s, dl = a, 1 / a, 1 / a
    for _ in range(1000):
      ap += 1; dl *= x / ap; s += dl
      if abs(dl) < abs(s) * 1e-13: break
    return max(0.0, min(1.0, 1 - s * exp(-x + a * log(x) - gln)))
  b, c = x + 1 - a, 1e30; d = h = 1 / b
  for i in range(1, 1000):
    an = -i * (i - a); b += 2; d = 1 / (an * d + b or 1e-30); c = b + an / (c or 1e-30); dl = d * c; h *= dl
    if abs(dl - 1) < 1e-13: break
  return max(0.0, min(1.0, exp(-x + a * log(x) - gln) * h))
def chi2_sf(x, df):
  if x <= 0: return 1.0
  return erfc(sqrt(x / 2)) if df == 1 else (exp(-x / 2) if df == 2 else gamma_q(df / 2, x / 2))
def chi2_ppf(p, df):
  if df == 2: return -2 * log(1 - p)
  z, t = norm_ppf(p), 2 / (9 * df); x = max(1e-9, df * ((1 - t + z * sqrt(t)) ** 3))
  a, gln, tq = df / 2, lgamma(df / 2), 1 - p
  for _ in range(10):
    if abs(err := gamma_q(a, x / 2) - tq) < 1e-11: break
    if (pdf := exp((a - 1) * log(x / 2) - x / 2 - gln) / 2) <= 1e-300: break
    x = max(1e-9, x + err / pdf)
  return x
def fisher_exact_2x2(a, b, c, d):
  r1, r2, c1, n = a + b, c + d, a + c, a + b + c + d
  if not n: return 1.0
  den = comb(n, c1); p0 = comb(r1, a) * comb(r2, c1 - a) / den
  return min(1.0, sum(px for x in range(max(0, c1 - r2), min(r1, c1) + 1) if (px := comb(r1, x) * comb(r2, c1 - x) / den) <= p0 * (1.0 + 1e-12)))


def calc_unit_econ(gross_price, vat_rate=0, cogs=0, shipping=0, gross_shipping=0, return_rate=0, resell_rate=0.8, return_ops=0, card_fee_pct=0, card_fee_fixed=0, support_cost=0, support_ret_cost=0, target_margin=0, ad_spend=None, cpa=None, platform_rev=None, new_rev=None, repeat_rev=None, new_orders=None, overhead=0, currency=""):
  gp, gs, tau, rr, rho = D(gross_price), D(gross_shipping), D(vat_rate), D(return_rate), D(resell_rate)
  if 1 + tau <= 0: return {"error": "vat_rate must be > -1"}
  cg = gp + gs; ex = cg / (1 + tau); r_real = ex * (1 - rr); fee = D(card_fee_pct) * cg + D(card_fee_fixed)
  vc = D(cogs) * (1 - rr * rho) + D(shipping) + rr * D(return_ops) + fee + D(support_cost) + rr * D(support_ret_cost)
  cm = r_real - vc; mct = cm - D(target_margin) * r_real; ncm = gp - (D(cogs) + D(shipping) + fee + D(support_cost))
  warns = (["UNDERWATER_UNIT_ECON: CM<=0."] if cm <= 0 else []) + ([f"VAT_STRIPPED: /(1+{float(tau):.4f}); fee on gross ({R(cg)})."] if tau > 0 else [])
  out = {"currency": currency or "XXX", "gross_checkout": R(cg), "ex_vat_revenue": R(ex), "vat_collected": R(cg - ex), "realized_net_revenue": R(r_real), "card_fee_nonrefundable": R(fee, "0.001"), "variable_cost_total": R(vc, "0.001"), "contribution_margin": R(cm, "0.001"), "cm_pct_net": R(cm / r_real * 100) if r_real > 0 else 0.0, "cm_pct_gross": R(cm / gp * 100) if gp > 0 else 0.0, "max_cpa": R(cm), "max_cpa_target": R(mct), "be_roas_net": R(r_real / cm) if cm > 0 else None, "be_roas_platform": R(gp / cm) if cm > 0 else None, "naive_be_roas": R(gp / ncm) if ncm > 0 else None, "target_roas_net": R(r_real / mct) if mct > 0 else None, "target_roas_platform": R(gp / mct) if mct > 0 else None}
  ec = D(cpa) if cpa is not None else ((D(ad_spend) / (D(platform_rev) / gp)) if (ad_spend and platform_rev and gp > 0) else None)
  if ec and ec > 0:
    poas = cm / ec
    out.update(cpa_evaluated=R(ec), poas=R(poas, "0.001"), net_profit_per_order=R(cm - ec), platform_roas_at_cpa=R(gp / ec), realized_roas_at_cpa=R(r_real / ec))
    if poas < 1: warns.append(f"POAS_BELOW_BREAKEVEN: {R(poas, '0.001')}x.")
  if ad_spend and D(ad_spend) > 0:
    sd, ld = D(ad_spend), D(ad_spend) + D(overhead)
    if new_rev is not None or repeat_rev is not None:
      nr, tr = D(new_rev or 0), D(new_rev or 0) + D(repeat_rev or 0)
      out.update(mer=R(tr / sd, "0.001"), amer_media=R(nr / sd, "0.001"), mer_loaded=R(tr / ld, "0.001") if ld > 0 else None, amer_loaded=R(nr / ld, "0.001") if ld > 0 else None)
    elif platform_rev is not None:
      pr = D(platform_rev); out.update(mer=R(pr / sd, "0.001"), mer_loaded=R(pr / ld, "0.001") if ld > 0 else None)
    if new_orders and new_orders > 0: out.update(ncac_media=R(sd / D(new_orders)), cac_loaded=R(ld / D(new_orders)) if ld > 0 else None)
  out["warnings"] = warns; return out


def calc_payback(cac, monthly_gp, churn_rates=None, monthly_churn=None, max_months=120):
  if monthly_gp <= 0 or cac < 0: return {"error": "monthly_gp must be > 0 and cac >= 0"}
  rates = [float(x) for x in churn_rates] if churn_rates else [float(monthly_churn or 0.0)]
  if any(r < 0 for r in rates): return {"error": "churn must be >= 0"}
  sc = rates[0] if len(rates) == 1 else None; surv, cum, tex, p12 = 1.0, 0.0, None, []
  for m in range(1, max_months + 1):
    if m > 1: surv *= max(0.0, 1.0 - rates[min(m - 2, len(rates) - 1)])
    gm = surv * monthly_gp; prev = cum; cum += gm
    if m <= 12: p12.append({"month": m, "survival": r4(surv), "gp": r2(gm), "cum_gp": r2(cum)})
    if tex is None and cum >= cac and gm > 0: tex = (m - 1) + (cac - prev) / gm; break
  ltv = (monthly_gp / sc) if (sc and 0 < sc < 1) else (monthly_gp if (sc and sc >= 1) else None); tg, uw, warns = None, False, []
  if sc and sc > 0:
    if ltv is not None and cac >= ltv: uw, tex = True, None; warns.append(f"COHORT_UNDERWATER: CAC ({cac:.2f})>=GP_0/c_m ({ltv:.2f}).")
    elif sc < 1: tg = log(1.0 - (cac * sc) / monthly_gp) / log(1.0 - sc)
  elif tex is None: uw = True; warns.append(f"COHORT_UNDERWATER: CumGP<{cac:.2f}.")
  tf = (cac / (monthly_gp * ((1.0 - sc) ** 12))) if (sc and 0 < sc < 1) else None
  return {"cac": cac, "monthly_gp": monthly_gp, "scalar_churn": sc, "ltv_inf": r2(ltv) if ltv else None, "t_exact_months": r2(tex) if tex is not None else None, "t_geom_months": r2(tg) if tg is not None else None, "t_naive_zero_churn": r2(cac / monthly_gp), "t_flawed_discounted_comparison": r2(tf) if tf else None, "underwater": uw, "first_12m": p12, "warnings": warns}


def calc_poisson(target_cpa, spend, conversions=0, alpha=0.05, maturity=1.0, cv_aov=0.0):
  if target_cpa <= 0 or spend < 0 or not (0.0 < alpha < 1.0): return {"error": "Invalid target_cpa, spend, or alpha"}
  mat, k = max(0.01, min(1.0, float(maturity))), max(0, int(conversions)); m = spend / target_cpa; lam = m * mat
  fn_k = gamma_q(k + 1, lam); fn_z = exp(-m) if m < 700 else 0.0
  mc = 0.5 * chi2_ppf(1.0 - alpha, 2 * (k + 1)); ma = mc / mat
  v = "MATURITY_WAIT" if (mat < 0.80 and m < ma) else ("KILL_CANDIDATE" if m >= ma else "HOLD_INSUFFICIENT_SPEND")
  return {"spend": r2(spend), "target_cpa": r2(target_cpa), "conversions": k, "spend_multiple": r3(m), "maturity": mat, "fn_prob_zero_raw": round(fn_z, 6), "fn_prob_k_effective": round(fn_k, 6), "m_crit_mature": r3(mc), "m_adj_k": r3(ma), "m_adj_zero": r3(3.0 / mat), "required_spend_at_alpha": r2(ma * target_cpa), "roas_aov_variance_multiplier": r3(1.0 + cv_aov ** 2), "verdict": v}


def calc_consolidation(daily_budget, target_cpa, platform="meta", active_adsets=1, active_ads=1, test_share=0.25, eval_mult=2.0, google_floor=30):
  if target_cpa <= 0: return {"error": "target_cpa must be > 0"}
  pl = platform.lower(); wk, mo = (daily_budget * 7.0) / target_cpa, (daily_budget * 30.4) / target_cpa
  fl, md, mu = ("50/wk per ad set", (50.0 / 7.0) * target_cpa, int(wk // 50)) if pl in ("meta", "tiktok") else (f"{google_floor}/30d (15/30d tROAS)", (google_floor / 30.4) * target_cpa, int(mo // google_floor))
  ag, at = int((daily_budget * 14.0) // (2.0 * target_cpa)), int((test_share * daily_budget * 14.0) // (eval_mult * target_cpa))
  flags = (["UNDER_LEARNING_FLOOR"] if mu == 0 else ([f"OVER_FRAGMENTED:{active_adsets}>{mu}"] if active_adsets > mu else [])) + ([f"AD_SPRAWL:{active_ads}>{ag}"] if active_ads > max(1, ag) else [])
  return {"platform": pl, "daily_budget": r2(daily_budget), "target_cpa": r2(target_cpa), "expected_weekly_convs": r2(wk), "expected_30d_convs": r2(mo), "learning_floor": fl, "min_daily_budget_per_unit": r2(md), "max_adsets": mu, "active_adsets": active_adsets, "ad_count_ceiling_gross": ag, "ad_count_ceiling_test_pool": at, "active_ads": active_ads, "flags": flags}


def calc_pacing(monthly_budget, mtd_spend, days_elapsed, days_in_month=30, recent_1h_spend=None, recent_6h_spend=None, recent_5m_spend=None, recent_30m_spend=None, error_budget_pct=0.05):
  if monthly_budget <= 0 or days_in_month <= 0: return {"error": "monthly_budget and days_in_month must be > 0"}
  de = max(0.01, float(days_elapsed)); proj = (mtd_spend / de) * days_in_month; vp = (proj - monthly_budget) / monthly_budget * 100.0
  th, wa = monthly_budget / (days_in_month * 24.0), (error_budget_pct * monthly_budget) / (days_in_month * 24.0)
  bn = lambda hr: r2(max(0.0, hr - th) / wa) if (hr is not None and wa > 0) else None
  b1, b5 = bn(recent_1h_spend), bn(recent_5m_spend * 12.0 if recent_5m_spend is not None else None)
  b6, b30 = bn(recent_6h_spend / 6.0 if recent_6h_spend is not None else None), bn(recent_30m_spend * 2.0 if recent_30m_spend is not None else None)
  tier, sc = "OK", True
  if b1 is not None and b1 >= 14.4 and (b5 is None or b5 >= 14.4): tier, sc = "TIER_1_PAGE_AUTO_PAUSE", b5 is not None
  elif b6 is not None and b6 >= 6.0 and (b30 is None or b30 >= 6.0): tier, sc = "TIER_2_PAGE_CAP", b30 is not None
  elif (b6 is not None and b6 >= 3.0) or vp >= 15.0: tier = "TIER_3_SLACK"
  elif (b6 is not None and b6 >= 1.0) or abs(vp) >= 5.0: tier = "TIER_4_TICKET"
  rd = max(0.0, days_in_month - de)
  return {"monthly_budget": r2(monthly_budget), "mtd_spend": r2(mtd_spend), "expected_mtd_spend": r2(monthly_budget * de / days_in_month), "projected_month_end_spend": r2(proj), "variance_pct": r2(vp), "recommended_daily_remaining": r2((monthly_budget - mtd_spend) / rd) if rd > 0 else 0.0, "burn_rates": {"1h": b1, "5m_12to1": b5, "6h": b6, "30m_12to1": b30}, "sre_alert_tier": tier, "short_window_confirmed": sc}


def calc_abtest(a_vis, a_conv, b_vis, b_conv, alpha=0.05, power=0.80, mde=0.20, looks=1, look_index=None, ratio=0.5):
  nt = a_vis + b_vis
  if a_vis <= 0 or b_vis <= 0 or not (0 <= a_conv <= a_vis and 0 <= b_conv <= b_vis) or not (0.0 < ratio < 1.0) or not (0.0 < alpha < 1.0) or not (0.0 < power < 1.0) or mde == 0: return {"error": "Invalid parameters"}
  ea, eb = nt * ratio, nt * (1.0 - ratio); csrm = (a_vis - ea) ** 2 / ea + (b_vis - eb) ** 2 / eb
  psrm = chi2_sf(csrm, 1); srm = psrm < 0.001; p1, p2, tc = a_conv / a_vis, b_conv / b_vis, a_conv + b_conv
  ec = [a_vis * tc / nt, a_vis * (nt - tc) / nt, b_vis * tc / nt, b_vis * (nt - tc) / nt]
  uf = nt < 20 or min(ec) < 5.0; pp = tc / nt; se = sqrt(pp * (1.0 - pp) * (1.0 / a_vis + 1.0 / b_vis)) if 0 < pp < 1 else 0.0
  z = (p2 - p1) / se if se > 0 else 0.0; pz = 2.0 * (1.0 - norm_cdf(abs(z)))
  pf = fisher_exact_2x2(a_conv, a_vis - a_conv, b_conv, b_vis - b_conv) if (uf or nt <= 5000) else None
  ppri = pf if (uf and pf is not None) else pz
  intr = looks > 1 and (look_index is None or look_index < looks); eff_a = 0.001 if intr else alpha
  pb = min(0.999, p1) if p1 > 0 else 0.02; pa = max(1e-6, min(0.9999, pb * (1.0 + mde))); dl = abs(pa - pb)
  if dl > 1e-12:
    za, zb, pbar = norm_ppf(1.0 - alpha / 2.0), norm_ppf(power), 0.5 * (pb + pa)
    nf = ((za * sqrt(2 * pbar * (1 - pbar)) + zb * sqrt(pb * (1 - pb) + pa * (1 - pa))) ** 2) / (dl ** 2)
    ncps = (nf / 4.0) * ((1.0 + sqrt(1.0 + 4.0 / (nf * dl))) ** 2)
  else: nf = ncps = None
  v = "INVALID_SRM" if srm else ((("STOP_EARLY_HP_" if intr else "SIG_WIN_") + ("B" if p2 > p1 else "A")) if ppri <= eff_a else "INSUFFICIENT_DATA_DO_NOT_CHANGE")
  return {"a_rate": round(p1, 6), "b_rate": round(p2, 6), "relative_lift_pct": r2((p2 - p1) / p1 * 100) if p1 > 0 else None, "srm_chi2": r4(csrm), "srm_p_value": float(f"{psrm:.6g}"), "srm_failed": srm, "test_used": "fisher_exact" if uf else "pooled_z", "min_expected_cell": r2(min(ec)), "z_stat": r4(z), "p_value": float(f"{ppri:.6g}"), "p_value_z": float(f"{pz:.6g}"), "p_value_fisher": float(f"{pf:.6g}") if pf is not None else None, "interim_haybittle_peto": intr, "effective_alpha": eff_a, "required_n_per_arm_fleiss": int(ceil(nf)) if nf is not None else None, "required_n_per_arm_cps": int(ceil(ncps)) if ncps is not None else None, "verdict": v}


def calc_pause_test(pre_daily_mean, pre_daily_sd, pre_weeks, pause_weeks, weekly_spend=None, pause_daily_mean=None, alpha=0.05, power=0.80):
  if pre_daily_mean <= 0 or pre_weeks <= 0 or pause_weeks <= 0: return {"error": "Inputs must be > 0"}
  lw = pre_daily_mean * 7.0; cvw = (pre_daily_sd / sqrt(7.0)) / pre_daily_mean if pre_daily_sd >= 0 else 0.0
  se = sqrt((cvw ** 2 + 1.0 / lw) * (1.0 / pause_weeks + 1.0 / pre_weeks)); za, zb = norm_ppf(1.0 - alpha / 2.0), norm_ppf(power); mde = (za + zb) * se
  out = {"pre_weekly_mean": r2(lw), "weekly_cv": r4(cvw), "se_rel": r4(se), "mde_pct": r2(mde * 100), "pause_weeks": pause_weeks, "pre_weeks": pre_weeks}
  if pause_daily_mean is None: out["verdict"] = "POWER_PLAN_ONLY"; return out
  dr = (pre_daily_mean - pause_daily_mean) / pre_daily_mean; lo, hi = dr - za * se, dr + za * se; dw = (pre_daily_mean - pause_daily_mean) * 7.0
  v = "CANT_TELL_YET" if pause_weeks < 2.0 else ("BRINGS_CALLS" if lo > 0 else ("NO_DETECTABLE_LIFT" if (hi <= 0 or (dr <= 0.02 and mde <= 0.25)) else "CANT_TELL_YET"))
  out.update(pause_weekly_mean=r2(pause_daily_mean * 7), observed_drop_pct=r2(dr * 100), ci95_drop_pct=[r2(lo * 100), r2(hi * 100)], estimated_weekly_incremental=r2(dw), verdict=v)
  if weekly_spend is not None and dw > 0: out["cost_per_extra_unit"] = r2(weekly_spend / dw)
  return out


def calc_decompose(cpa0, cpm0, ctr0, cvr0, cpa1, cpm1, ctr1, cvr1):
  a, b = max(cpa0, 1e-10), max(cpa1, 1e-10)
  lm = (0.5 * (a + b) - ((b - a) ** 2) / (6.0 * (a + b))) if abs(b - a) / a < 1e-6 else (b - a) / log(b / a)
  dt = b - a; dcpm, dctr, dcvr = lm * log(max(cpm1, 1e-10) / max(cpm0, 1e-10)), -lm * log(max(ctr1, 1e-10) / max(ctr0, 1e-10)), -lm * log(max(cvr1, 1e-10) / max(cvr0, 1e-10))
  gs = abs(dcpm) + abs(dctr) + abs(dcvr); cr = (gs / abs(dt)) if abs(dt) > 1e-10 else float("inf"); sup = (abs(dt) / a < 0.05) or (cr > 2.5)
  return {"cpa0": r4(a), "cpa1": r4(b), "delta_cpa": r4(dt), "rel_change_pct": r2(dt / a * 100), "currency_bridge": {"cpm": r4(dcpm), "ctr": r4(dctr), "cvr": r4(dcvr), "residual": r4(dt - dcpm - dctr - dcvr)}, "cancellation_ratio": r3(cr) if isfinite(cr) else None, "signed_shares_suppressed": sup, "signed_pct_shares": None if sup else {"cpm": r2(dcpm / dt * 100), "ctr": r2(dctr / dt * 100), "cvr": r2(dcvr / dt * 100)}, "gross_activity_shares_pct": {"cpm": r2(abs(dcpm) / gs * 100) if gs else 0.0, "ctr": r2(abs(dctr) / gs * 100) if gs else 0.0, "cvr": r2(abs(dcvr) / gs * 100) if gs else 0.0}}


def kitagawa_decompose(segments, metric="cpa"):
  m = metric.lower(); wk, nk = ("conv", "spend") if m == "cpa" else ("spend", "rev")
  tw0, tw1 = sum(float(s[f"{wk}0"]) for s in segments), sum(float(s[f"{wk}1"]) for s in segments)
  tn0, tn1 = sum(float(s[f"{nk}0"]) for s in segments), sum(float(s[f"{nk}1"]) for s in segments)
  if tw0 <= 0 or tw1 <= 0: return {"error": f"Zero {wk}"}
  a0, a1, rate, mix, nz = tn0 / tw0, tn1 / tw1, 0.0, 0.0, 0
  for s in segments:
    v0, v1 = float(s[f"{wk}0"]), float(s[f"{wk}1"])
    w0, w1 = v0 / tw0, v1 / tw1
    r0 = float(s[f"{nk}0"]) / v0 if v0 > 0 else 0.0
    r1 = float(s[f"{nk}1"]) / v1 if v1 > 0 else 0.0
    rate += 0.5 * (w0 + w1) * (r1 - r0); mix += 0.5 * (r0 + r1) * (w1 - w0)
    if v0 > 0 and v1 > 0: nz += 1
  ad = a1 - a0; simp = nz >= 2 and ad != 0 and rate != 0 and ((ad > 0 and rate < 0) or (ad < 0 and rate > 0))
  return {"metric": m, "denominator_weight": wk, "agg0": r4(a0), "agg1": r4(a1), "agg_delta": r4(ad), "rate_effect": r4(rate), "mix_effect": r4(mix), "simpsons_paradox_detected": simp}
