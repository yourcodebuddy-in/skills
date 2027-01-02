#!/usr/bin/env python3
"""CLI dispatcher for ads-receipts (stdlib only)."""
import argparse, json, sys
from pathlib import Path

sys.dont_write_bytecode = True
if str(Path(__file__).resolve().parent) not in sys.path: sys.path.insert(0, str(Path(__file__).resolve().parent))
from copy_lint import lint_copy_file
from csv_audit import audit_csv_paths
from econ_math import calc_abtest, calc_consolidation, calc_decompose, calc_pacing, calc_pause_test, calc_payback, calc_poisson, calc_unit_econ
from ledger_report import check_ledger, diff_snapshots, render_report
from lp_scan import scan_lp


def _summary(p):
  if "error" in p: return f"ERROR: {p['error']}"
  if "before_total" in p and "after_total" in p:
    out = [f"Diff: before={p['before_total']} after={p['after_total']} (resolved={p['resolved_count']}, remaining={p['remaining_count']}, new={p['new_count']})"]
    for lbl, key in (("RESOLVED", "resolved"), ("NEW", "new"), ("REMAINING", "remaining")):
      for item in p.get(key, []):
        out.append(f"- [{lbl}] [{item.get('severity','info').upper()}] {item.get('code')} ({item.get('target','-')}): {item.get('message')}")
    return "\n".join(out)
  tgt = p.get("target") or p.get("source") or (",".join(f["name"] for f in p.get("files", [])) if "files" in p else "ads-receipts")
  out = [f"Target: {tgt}"] + (["SIGNAL_STOP: TRUE"] if p.get("signal_stop") else [])
  if "totals" in p: out.append(f"Totals ({p.get('currency','XXX')}): {p['totals']}")
  if "summary" in p: out.append(f"Summary: {p['summary']}")
  if "issues" in p:
    rk = {"blocker": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
    out += [f"- [{i.get('severity','info').upper()}] {i.get('code')} ({i.get('target','-')}): {i.get('message')}" for i in sorted(p.get("issues", []), key=lambda x: (rk.get(x.get("severity", "info"), 9), x.get("code", "")))]
  elif "totals" not in p and "summary" not in p:
    for k, v in p.items():
      if k in ("first_12m",): continue
      out.append(f"- {k}: {v}")
  return "\n".join(out + (["Gaps: " + ", ".join(p["gaps"])] if p.get("gaps") else []))


def _emit(p, out=None, summary=False):
  txt = json.dumps(p, indent=2, ensure_ascii=False, allow_nan=False)
  if out:
    op = Path(out); op.parent.mkdir(parents=True, exist_ok=True); op.write_text(txt + "\n", "utf-8")
    print(_summary(p) + f"\n\nFull JSON: {op}" if summary else f"Wrote {op} ({p.get('summary','ok')})")
  else: print(_summary(p) if summary else txt)
  return int("error" in p)


def _af(sp, spec):
  for tok in spec.split():
    tp = int if tok.endswith("i") else float; t = tok[:-1] if tok.endswith("i") else tok
    if t.endswith("!"): sp.add_argument(f"--{t[:-1]}", type=tp, required=True)
    elif "=" in t: k, v = t.split("=", 1); sp.add_argument(f"--{k}", type=tp, default=tp(v))
    else: sp.add_argument(f"--{t}", type=tp, default=None)
  return sp


def main(argv=None):
  ap = argparse.ArgumentParser(prog="ads.py", description="Deterministic paid-media receipt engine.")
  sub = ap.add_subparsers(dest="cmd", required=True)
  p = _af(sub.add_parser("audit-csv"), "target-cpa backend-conv backend-rev conversion-lag-days=7i")
  p.add_argument("inputs", nargs="+"); p.add_argument("--currency"); p.add_argument("--summary", action="store_true"); p.add_argument("--out")
  p = sub.add_parser("scan-lp"); p.add_argument("target"); p.add_argument("--gtm"); p.add_argument("--ad-copy"); p.add_argument("--no-network", action="store_true"); p.add_argument("--summary", action="store_true"); p.add_argument("--out")
  p = sub.add_parser("lint-copy"); p.add_argument("file"); p.add_argument("--platform"); p.add_argument("--vertical"); p.add_argument("--export-safe-csv"); p.add_argument("--summary", action="store_true"); p.add_argument("--out")

  ms = sub.add_parser("math").add_subparsers(dest="mcmd", required=True)
  def _mp(name, spec):
    sp = _af(ms.add_parser(name), spec)
    sp.add_argument("--summary", action="store_true"); sp.add_argument("--out")
    return sp
  _mp("unit-econ", "gross-price! gross-shipping=0 vat-rate=0 cogs=0 shipping=0 return-rate=0 resell-rate=0.8 return-ops=0 card-fee-pct=0 card-fee-fixed=0 support-cost=0 support-ret-cost=0 target-margin=0 ad-spend cpa platform-rev new-rev repeat-rev new-ordersi overhead=0").add_argument("--currency", default="")
  _mp("payback", "cac! monthly-gp! churn max-months=120i").add_argument("--churn-rates")
  _mp("poisson", "target-cpa! spend! conversions=0i alpha=0.05 maturity=1.0 cv-aov=0")
  _mp("consolidation", "daily-budget! target-cpa! active-adsets=1i active-ads=1i test-share=0.25").add_argument("--platform", choices=("meta", "google", "tiktok"), default="meta")
  _mp("pacing", "monthly-budget! mtd-spend! days-elapsed! days-in-month=30i recent-1h-spend recent-6h-spend recent-5m-spend recent-30m-spend error-budget-pct=0.05")
  _mp("abtest", "a-vis!i a-conv!i b-vis!i b-conv!i alpha=0.05 power=0.8 mde=0.2 looks=1i look-indexi ratio=0.5")
  _mp("srm", "a-vis!i b-vis!i ratio=0.5")
  _mp("pause-test", "pre-daily-mean! pre-daily-sd! pre-weeks! pause-weeks! weekly-spend pause-daily-mean")
  _mp("decompose", "cpa0! cpm0! ctr0! cvr0! cpa1! cpm1! ctr1! cvr1!")
  p = sub.add_parser("check"); p.add_argument("audit_dir"); p.add_argument("--summary", action="store_true")
  p = sub.add_parser("report"); p.add_argument("audit_dir"); p.add_argument("--summary", action="store_true")
  p = sub.add_parser("diff"); p.add_argument("before"); p.add_argument("after"); p.add_argument("--summary", action="store_true"); p.add_argument("--out")

  a = ap.parse_args(argv)
  if a.cmd == "audit-csv": return _emit(audit_csv_paths(a.inputs, a.target_cpa, a.currency, a.backend_conv, a.backend_rev, a.conversion_lag_days), a.out, a.summary)
  if a.cmd == "scan-lp": return _emit(scan_lp(a.target, a.gtm, a.ad_copy, a.no_network), a.out, a.summary)
  if a.cmd == "lint-copy": return _emit(lint_copy_file(a.file, a.platform, a.vertical, a.export_safe_csv), a.out, a.summary)
  if a.cmd == "diff": return _emit(diff_snapshots(a.before, a.after), a.out, a.summary)
  if a.cmd == "check":
    ok, errs, pr = check_ledger(a.audit_dir)
    print(f"PASS ({len(pr['findings'])} findings, {len(pr['areas'])} areas)" if ok else "\n".join(f"ERROR: {e}" for e in errs)); return int(not ok)
  if a.cmd == "report":
    try: render_report(a.audit_dir); print(f"Wrote {Path(a.audit_dir) / 'REPORT.md'}"); return 0
    except ValueError as e: print(e, file=sys.stderr); return 1
  out_f, sum_f = getattr(a, "out", None), getattr(a, "summary", False)
  kw = {k: v for k, v in vars(a).items() if k not in ("cmd", "mcmd", "out", "summary")}
  if a.mcmd == "srm":
    r = calc_abtest(a_vis=kw["a_vis"], a_conv=0, b_vis=kw["b_vis"], b_conv=0, ratio=kw["ratio"])
    if "error" in r: return _emit(r, out_f, sum_f)
    return _emit({"target": "srm", "srm_chi2": r["srm_chi2"], "srm_p_value": r["srm_p_value"], "srm_failed": r["srm_failed"], "verdict": "INVALID_SRM" if r["srm_failed"] else "PASS_SRM", "summary": f"SRM chi2={r['srm_chi2']} p={r['srm_p_value']} ({'INVALID' if r['srm_failed'] else 'OK'})"}, out_f, sum_f)
  if a.mcmd == "payback":
    kw["monthly_churn"] = kw.pop("churn")
    try: kw["churn_rates"] = [float(x) for x in kw["churn_rates"].split(",") if x.strip()] if kw["churn_rates"] else None
    except ValueError as e: return _emit({"error": f"Invalid --churn-rates: {e}"}, out_f, sum_f)
  return _emit({"unit-econ": calc_unit_econ, "payback": calc_payback, "poisson": calc_poisson, "consolidation": calc_consolidation, "pacing": calc_pacing, "abtest": calc_abtest, "pause-test": calc_pause_test, "decompose": calc_decompose}[a.mcmd](**kw), out_f, sum_f)


if __name__ == "__main__": raise SystemExit(main())
