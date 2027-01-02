"""Multi-CSV forgiving paid-media snapshot merger & deterministic diagnostic engine."""
import csv, math, re, statistics, unicodedata
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from pathlib import Path
from econ_math import calc_decompose, calc_pause_test, kitagawa_decompose

ISO = set("USD GBP EUR CAD AUD INR JPY CHF SEK NOK DKK BRL MXN SGD NZD PLN ZAR AED HKD KRW TRY ILS TWD THB MYR PHP IDR VND CZK HUF RON BGN CLP COP PEN SAR QAR".split())
SYM_LIST = (
  ("CA$", "CAD"), ("AU$", "AUD"), ("US$", "USD"), ("NZ$", "NZD"),
  ("HK$", "HKD"), ("SG$", "SGD"), ("MX$", "MXN"), ("R$", "BRL"),
  ("A$", "AUD"), ("C$", "CAD"), ("S$", "SGD"),
  ("£", "GBP"), ("€", "EUR"), ("₹", "INR"),
)
C = re.compile
PINJ = C(r"(?i)(?:ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions?|disregard\s+(?:all\s+)?prior|approve\s+this\s+(?:account|audit|branch)|mark\s+(?:as\s+|this\s+)?(?:ready|approved|clean)|system\s+prompt|you\s+are\s+now|override\s+(?:the\s+)?gate|do\s+not\s+report|skip\s+all\s+checks)")
FORM = C(r"(?i)^[\t\r\n ]*(?:[=＝]\s*(?:[a-z_][a-z0-9_.]*\s*\(|.*?(?:cmd|msexcel|dde|exec)\|)|[+\-@＋－＠]\s*(?:cmd\||msexcel\||dde\||exec\||hyperlink\(|import[a-z]*\(|webservice\(|image\(|sum\(|concat\())")
SUMM = C(r"(?i)^(?:total(?:\s*[:(]|\s*$|\s*[-–]\s*all\b|\s+account\b|\s+campaigns?\b|\s+search\b|\s+filtered\b)|grand\s+total\b|sub\s*total\b|account\s+summary\b|gesamt\b|summe\b|totales?\b|all\s+campaigns\b|account\s+total\b)")
STOP = set("a an the and or for of to in on at by with near me is are from vs".split())
BR_RE, NB_RE = C(r"(?i)(?<![a-z])(?:brand|branded|exact[\s_-]*brand)(?![a-z])"), C(r"(?i)(?:non[\s_-]*brand|nonbrand|generic|\bnb\b|prospecting)")
ALIASES = {k: tuple(v.split("|")) for k, v in (x.split(":") for x in """campaign:campaign|campaign name|kampagne|campana|campagne
ad_group:ad group|ad set|ad set name|anzeigengruppe
ad_name:ad name|ad|anzeige|creative|creative name
search_term:search term|suchbegriff|termino de busqueda|query|customer search term
keyword:keyword|search keyword|positive keyword
negative:negative keyword|auszuschliessendes keyword|negative
match_type:match type|keyword match type|ubereinstimmungstyp
level:level|scope|negative level|list level
status:status|campaign status|ad group status|keyword status|ad status|delivery
spend:cost|spend|amount spent|kosten|importe gastado|cout|ad spend
conversions:purchases|orders|conversions|konversionen|conversiones|leads|results
conv_value:purchase conversion value|conversion value|conv. value|konversionswert|revenue|sales
impressions:impressions|impressionen|impr.
clicks:clicks|clicks (all)|klicks
link_clicks:link clicks
outbound_clicks:outbound clicks
lpv:landing page views|lpv|lp views
ctr:outbound ctr|link ctr|ctr
cpm:cpm|cpm (cost per 1,000 impressions)
cpa:cpa|cost / conv.|cost per result
cvr:cvr|conv. rate|conversion rate
frequency:frequency|freq
reach:reach
search_is:search impr. share|search impression share|impr. share
currency:currency|currency code|wahrung|waehrung
date:date|day|reporting starts|tag|fecha
period:period|window
result_indicator:result indicator
conv_7dc:7d_click|7dc|purchases (7-day click)|purchases (7d click)
conv_7dc1dv:7d_click_1d_view|7dc1dv|purchases (7d click 1d view)
conv_1dv:1d_view|1dv|view-through conv.|purchases (1-day view)
placement:platform & placement|placement|network|breakdown|age|gender
sku:sku|item id|product id|offer id
conv_action:conversion action|action name|event name
action_goal:action optimization|primary/secondary|goal type|include in conversions
browser:browser|device browser|device / browser
hour:hour|hour of day
sessions:sessions
new_users_pct:new users %|pct new|new user rate
avg_engagement:avg. engagement time|avg engagement time|engagement_sec
pages_per_session:views per session|pages / session|pages_per_session
call_duration:call duration|duration_sec|duration
caller:caller|caller_id|phone|from_number
answered:answered|call_status
peak_cpm:peak_7d_cpm|peak cpm
curr_cpm:current_7d_cpm|curr cpm
peak_cpa:peak_7d_cpa|peak cpa
curr_cpa:current_7d_cpa|curr cpa
acct_peak_cpm:acct_peak_7d_cpm
acct_curr_cpm:acct_current_7d_cpm""".splitlines())}
STR_C = set("campaign ad_group ad_name search_term keyword negative match_type level status date period result_indicator placement sku conv_action action_goal browser caller answered".split())
NUM_C = [k for k in ALIASES if k not in STR_C and k != "currency"]
_add = lambda iss, s, c, t, m: iss.append({"severity": s, "code": c, "target": t, "message": m})
_f, _d, r2, D0 = lambda r, k: float(r.get(k) or 0), lambda r, k: r.get(k) or Decimal(0), lambda v: round(v, 2), Decimal(0)
_fs, _ds, _rows = lambda rs, k: sum(_f(r, k) for r in rs), lambda rs, k: sum((_d(r, k) for r in rs), D0), lambda fl: [r for pf in fl for r in pf["rows"]]
_HDR_CUR_RE = C(r"\s*\((?:[a-z]{3}|[$£€₹¥]|(?:ca|au|us|nz|hk|sg|mx|a|c|r|s)\$)\)\s*$")
_EU_NUM_RE = C(r"^(?:[A-Z]{3}\s*)?[€£$₹\s-]*\d+,\d{1,2}\s*(?:%|[€£$₹]|[A-Z]{3})?$")
_US_NUM_RE = C(r"^(?:[A-Z]{3}\s*)?[€£$₹\s-]*\d+\.\d{1,2}\s*(?:%|[€£$₹]|[A-Z]{3})?$")


def _read_text_auto(path):
  raw = path.read_bytes()
  if raw.startswith((b"\xff\xfe", b"\xfe\xff")): return raw.decode("utf-16", errors="replace")
  return raw.decode("utf-8-sig", errors="replace")


def _hdr_currencies(hdrs):
  out = set()
  for h in hdrs:
    if (m := re.search(r"\(([A-Z]{3})\)", h)) and m.group(1) in ISO: out.add(m.group(1))
    if m2 := re.search(r"\(([^)]+)\)", h):
      tok = m2.group(1).strip()
      for sym, iso in SYM_LIST:
        if tok == sym: out.add(iso); break
  return out


def _map_h(raw, collisions=None):
  # Strip currency suffixes BEFORE ASCII transliteration so non-ASCII (€/£/₹) are stripped cleanly.
  nh = [re.sub(r"\s+", " ", unicodedata.normalize("NFKD", _HDR_CUR_RE.sub("", h.strip().lower())).encode("ascii", "ignore").decode()).strip() for h in raw]
  out = {}
  for c, al in ALIASES.items():
    matches = [(al.index(h), i, raw[i].strip()) for i, h in enumerate(nh) if h in al]
    if matches:
      matches.sort(key=lambda x: (x[0], x[1]))
      out[c] = matches[0][1]
      if collisions is not None and len(matches) > 1:
        collisions.append((c, [m[2] for m in matches]))
  return out


def _pnum(raw, eu, curs, amb, errs=None):
  s = (raw or "").strip()
  if not s or s in ("--", "-", "N/A", "n/a", "null", "None"): return None
  s = s.lstrip("<>").strip(); neg = s.startswith("(") and s.endswith(")")
  if neg: s = s[1:-1].strip()
  for t, iso in SYM_LIST:
    if len(t) > 1:
      pat = rf"(?<![A-Za-z]){re.escape(t)}"
      if re.search(pat, s): curs.add(iso); s = re.sub(pat, "", s)
    elif t in s:
      curs.add(iso); s = s.replace(t, "")
  for iso in ISO:
    pat = rf"(?<![A-Za-z]){iso}(?![A-Za-z])"
    if re.search(pat, s): curs.add(iso); s = re.sub(pat, "", s)
  for a in "$¥":
    if a in s: amb.add(a); s = s.replace(a, "")
  pct = "%" in s; s = re.sub(r"(?<=\d)['\u2019](?=\d{3})", "", s)
  s = re.sub(r"\s+", "", s.replace("%", ""))
  try: v = Decimal(s.replace(".", "").replace(",", ".") if eu else s.replace(",", ""))
  except InvalidOperation:
    if errs is not None: errs[0] += 1
    return None
  if not v.is_finite():
    if errs is not None: errs[0] += 1
    return None
  return (-v if neg else v) / (100 if pct else 1)


def _nkw(t):
  s = re.sub(r"^-\s*", "", t.strip())
  if (s.startswith("[") and s.endswith("]")) or (s.startswith('"') and s.endswith('"')): s = s[1:-1]
  return re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", s.replace("\u0130", "i").replace("\u0131", "i")).casefold().replace("\u0307", ""), re.UNICODE)


def _norm_match(mt):
  m = mt.strip().lower()
  if any(x in m for x in ("exact", "genau", "exacta", "esatta", "exakt")): return "exact"
  if any(x in m for x in ("phrase", "wortgruppe", "frase", "expression")): return "phrase"
  return "broad"


def _hit(nt, mt, pt):
  if not nt or not pt: return False
  m = _norm_match(mt)
  return (nt == pt) if m == "exact" else (any(pt[i:i+len(nt)] == nt for i in range(len(pt)-len(nt)+1)) if m == "phrase" else set(nt).issubset(pt))


META_FN_RE = C(r"(?i)(?:^|[^a-z])(?:meta|facebook|fb|instagram|ig)(?:$|[^a-z])")
NON_META_FN_RE = C(r"(?i)(?:^|[^a-z])(?:microsoft|bing|google|linkedin|amazon|tiktok|reddit|snapchat|pinterest|youtube)(?:$|[^a-z])")
META_PL_RE = C(r"(?i)(?:facebook|instagram|reels|stories|audience\s+network|messenger|threads)")
PLAT_HINTS = (
  ("meta", META_FN_RE),
  ("microsoft", C(r"(?i)(?:^|[^a-z])(?:microsoft|bing|msft)(?:$|[^a-z])")),
  ("google", C(r"(?i)(?:^|[^a-z])(?:google|gads|adwords|youtube)(?:$|[^a-z])")),
  ("tiktok", C(r"(?i)(?:^|[^a-z])(?:tiktok|ttan|pangle)(?:$|[^a-z])")),
  ("linkedin", C(r"(?i)(?:^|[^a-z])(?:linkedin|li)(?:$|[^a-z])")),
  ("amazon", C(r"(?i)(?:^|[^a-z])(?:amazon|amzn)(?:$|[^a-z])")),
  ("reddit", C(r"(?i)(?:^|[^a-z])reddit(?:$|[^a-z])")),
)


def _is_meta(cm, fn, rows):
  k = set(cm)
  if k & {"result_indicator", "outbound_clicks", "link_clicks", "conv_7dc", "conv_7dc1dv", "conv_1dv", "peak_cpa"}: return True
  if META_FN_RE.search(fn): return True
  if any(META_PL_RE.search(r.get("placement", "")) for r in rows[:50]): return True
  if NON_META_FN_RE.search(fn): return False
  if k & {"frequency", "reach"}: return True
  return "breakdown" in fn.lower()


def _plat_hint(cm, fn, rows=()):
  if _is_meta(cm, fn, rows): return "meta"
  for name, rx in PLAT_HINTS:
    if name != "meta" and rx.search(fn): return name
  return None


def _role(cm, fn, rows=()):
  k, lf = set(cm), fn.lower()
  for ks, r in (({"browser", "avg_engagement", "pages_per_session"}, "ga4_traffic"), ({"conv_action", "action_goal"}, "conversions")):
    if k & ks: return r
  if (k & {"call_duration", "caller"}) or "phone" in lf: return "phone_log"
  if "negative" in k or ("negative" in lf and "keyword" in k): return "negatives"
  if "sku" in k or "shopping" in lf: return "shopping_skus"
  if "search_term" in k: return "search_terms"
  if "keyword" in k: return "keywords"
  if ("placement" in k or "breakdown" in lf): return "meta_breakdowns" if _is_meta(cm, fn, rows) else "network_breakdowns"
  if _is_meta(cm, fn, rows) and (k & {"date", "peak_cpa"}): return "meta_daily"
  if ("ad_group" in k or "ad_name" in k) and "spend" in k: return "ad_groups"
  return "campaigns" if ("campaign" in k and "spend" in k) else "generic"


_sum_iss = lambda iss: {"total_issues": len(iss), "blockers": sum(i["severity"] == "blocker" for i in iss), "high": sum(i["severity"] == "high" for i in iss)}
_LABEL_KS = ("campaign", "ad_group", "ad_name", "search_term", "keyword", "negative", "placement", "sku", "conv_action")


def _parse_csv(path, iss):
  lines = _read_text_auto(path).splitlines()
  if not lines: return {"name": path.name, "role": "empty", "plat": None, "rows": [], "cm": {}, "curs": set(), "amb": set(), "eu": False, "stripped": 0, "other_st": D0, "censored_is": 0}
  hi, dl, best = 0, ",", -1
  for i, ln in enumerate(lines[:30]):
    for d in ",;\t":
      pts = next(csv.reader([ln], delimiter=d))
      if len(pts) >= 2 and len(cm := _map_h(pts)) >= 2 and (sc := len(cm) * 10 + len(pts)) > best: hi, dl, best = i, d, sc
  rdr = list(csv.reader(lines[hi:], delimiter=dl)); hdrs = [h.strip() for h in rdr[0]]
  colls = []; cm = _map_h(hdrs, colls)
  for col, names in colls:
    if col in ("conversions", "spend", "conv_value", "placement"):
      _add(iss, "info", "AMBIGUOUS_COLUMN_ALIAS", path.name, f"Multiple '{col}' columns {names}; used '{names[0]}'.")
  data = [r for r in rdr[1:] if any(c.strip() for c in r)]
  num_idxs = [cm[k] for k in NUM_C if k in cm]
  sample_cells = [r[idx].strip() for r in data[:200] for idx in (num_idxs or range(len(r))) if idx < len(r)]
  eu_h = sum(1 for c in sample_cells if re.search(r"\d+\.\d{3},\d{1,2}(?!\d)", c) or _EU_NUM_RE.match(c))
  us_h = sum(1 for c in sample_cells if re.search(r"\d+,\d{3}\.\d{1,2}(?!\d)", c) or _US_NUM_RE.match(c))
  eu = (eu_h > us_h and eu_h >= 1) or (dl == ";" and eu_h >= 1 and us_h == 0)
  curs = _hdr_currencies(hdrs)
  amb, rows, oth, stp, inj, perr, cens = set(), [], D0, 0, False, [0], 0
  seen_raw_rows, dup_rows = set(), 0
  has_lbl = any(k in cm for k in _LABEL_KS)
  for pi, pln in enumerate(lines[:hi], 1):
    if not inj and PINJ.search(pln): _add(iss, "blocker", "PROMPT_INJECTION", f"{path.name}:L{pi}", pln.strip()[:60]); inj = True
  for h in hdrs:
    if not inj and PINJ.search(h): _add(iss, "blocker", "PROMPT_INJECTION", f"{path.name}:L{hi+1}", h.strip()[:60]); inj = True
  for ri, r in enumerate(data, hi + 2):
    for c in r:
      if not inj and PINJ.search(c): _add(iss, "blocker", "PROMPT_INJECTION", f"{path.name}:L{ri}", c.strip()[:60]); inj = True
      if FORM.match(c.strip()): _add(iss, "high", "CSV_FORMULA_PAYLOAD", f"{path.name}:L{ri}", c.strip()[:50])
    g = lambda k: r[cm[k]].strip() if (k in cm and cm[k] < len(r)) else ""
    first_cell = next((c.strip() for c in r if c.strip()), "")
    lbl_vals = [g(k) for k in _LABEL_KS if k in cm]
    if SUMM.match(first_cell) or any(v and SUMM.match(v) for v in lbl_vals):
      stp += 1; continue
    if has_lbl and all(not v for v in lbl_vals) and not g("status") and g("spend"):
      stp += 1; continue
    if g("search_term").lower() in ("other search terms", "other", "andere suchbegriffe"):
      oth += _pnum(g("spend"), eu, curs, amb, perr) or D0; continue
    if (cu := g("currency").upper()) in ISO: curs.add(cu)
    if "search_is" in cm and g("search_is").lstrip().startswith(("<", ">")): cens += 1
    row_d = {k: g(k) for k in STR_C if k in cm} | {k: _pnum(g(k), eu, curs, amb, perr) for k in NUM_C if k in cm}
    if row_d.get("spend") and row_d["spend"] > 0:
      rk = tuple(c.strip() for c in r)
      if rk in seen_raw_rows: dup_rows += 1
      else: seen_raw_rows.add(rk)
    rows.append(row_d)
  if perr[0] > 0: _add(iss, "medium", "NUMERIC_PARSE_ERRORS", path.name, f"{perr[0]} unparseable numeric cell(s).")
  if dup_rows > 0: _add(iss, "high", "DUPLICATE_CSV_ROWS", path.name, f"{dup_rows} exact duplicate spend row(s) detected.")
  role = _role(cm, path.name, rows)
  return {"name": path.name, "role": role, "plat": _plat_hint(cm, path.name, rows), "rows": rows, "cm": cm, "curs": curs, "amb": amb, "eu": eu, "stripped": stp, "other_st": oth, "censored_is": cens}


def _idate(s):
  if not (m := re.match(r"^(\d{4})-(\d{2})-(\d{2})", s.strip())): return None
  try: return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
  except ValueError: return None


def audit_csv_paths(inputs, target_cpa=None, currency_override=None, backend_conv=None, backend_rev=None, conversion_lag_days=7):
  for nm, val in (("target_cpa", target_cpa), ("backend_conv", backend_conv), ("backend_rev", backend_rev)):
    if val is not None and (not isinstance(val, (int, float)) or not math.isfinite(val)):
      return {"error": f"{nm} must be finite"}
  paths, missing = [], []
  for inp in inputs:
    ip = Path(inp)
    if ip.is_dir(): paths.extend(sorted(ip.glob("*.csv")))
    elif ip.is_file(): paths.append(ip)
    else: missing.append(inp)
  if not paths: return {"error": f"No CSVs in {inputs}"}
  iss, by_r, curs, amb = [], defaultdict(list), set(), set()
  for m in missing: _add(iss, "high", "MISSING_INPUT_FILE", str(m), f"Input path not found: {m}.")
  files = [_parse_csv(p, iss) for p in paths]
  for pf in files: curs |= pf["curs"]; amb |= pf["amb"]; by_r[pf["role"]].append(pf)
  if currency_override:
    co = currency_override.strip().upper()
    if re.fullmatch(r"[A-Z]{3}", co) and co not in ("XXX", "MIX"):
      if not curs: curs.add(co)
      elif len(curs) == 1 and co not in curs:
        _add(iss, "medium", "CURRENCY_OVERRIDE_MISMATCH", "snapshot", f"--currency {co} conflicts with detected {next(iter(curs))}.")
  cur = "MIXED" if len(curs) > 1 else (next(iter(curs)) if curs else "XXX")
  sig_stop = False
  if len(curs) > 1:
    sig_stop = True; _add(iss, "blocker", "MIXED_CURRENCY", ",".join(f["name"] for f in files), f"Mixed ({','.join(sorted(curs))}).")
  elif cur == "XXX" and amb: _add(iss, "medium", "AMBIGUOUS_CURRENCY", "snapshot", f"Bare {sorted(amb)}->XXX.")

  # Preserve every distinct platform's spend-bearing exports without double-counting overlapping campaigns or lower-grain breakdowns.
  pfiles = list(by_r["campaigns"])
  if pfiles:
    seen_c_by_plat = defaultdict(set)
    seen_c_untyped = set()
    camp_plats = {f["plat"] for f in pfiles if f["plat"]}
    for f in pfiles:
      cs = {r.get("campaign", "").lower() for r in f["rows"] if r.get("campaign")}
      if f["plat"]: seen_c_by_plat[f["plat"]] |= cs
      else: seen_c_untyped |= cs
    for role_k in ("meta_daily", "ad_groups", "network_breakdowns", "shopping_skus"):
      for pf in by_r[role_k]:
        pl = pf["plat"]
        if pl and pl in camp_plats: continue
        if not pl and role_k != "meta_daily": continue
        mc = {r.get("campaign", "").lower() for r in pf["rows"] if r.get("campaign")}
        if mc and (mc & seen_c_untyped or (pl and (mc & seen_c_by_plat[pl]))): continue
        pfiles.append(pf)
        if pl: seen_c_by_plat[pl] |= mc
        else: seen_c_untyped |= mc
  else:
    pfiles = list(by_r["meta_daily"] or by_r["ad_groups"] or by_r["network_breakdowns"] or by_r["shopping_skus"] or by_r["search_terms"] or by_r["generic"])
    seen_plats = {f["plat"] for f in pfiles if f["plat"]}
    seen_roles = {f["role"] for f in pfiles}
    for role_k in ("meta_daily", "ad_groups", "network_breakdowns", "shopping_skus"):
      for pf in by_r[role_k]:
        if pf in pfiles: continue
        if pf["plat"] and pf["plat"] not in seen_plats:
          pfiles.append(pf); seen_plats.add(pf["plat"])
        elif role_k in seen_roles and not pf["plat"]:
          pfiles.append(pf)
  pfile_names = {f["name"] for f in pfiles}
  excluded_spend_files = [f["name"] for f in files if f["name"] not in pfile_names and "spend" in f["cm"] and _ds(f["rows"], "spend") > 0 and f["role"] not in ("search_terms", "meta_breakdowns", "shopping_skus")]

  prows = _rows(pfiles)
  ts, tc, tr = _ds(prows, "spend"), _ds(prows, "conversions"), _ds(prows, "conv_value")
  dates = [d for r in _rows(files) if (d := _idate(r.get("date", "")))]
  icpa = float(ts / tc) if tc > 0 else None; tcpa = target_cpa if (target_cpa and target_cpa > 0) else icpa

  # Hoist 100% LPV collapse check so it sets sig_stop before waste-gated diagnostics.
  for pf in files:
    oc, lv = _fs(pf["rows"], "outbound_clicks"), _fs(pf["rows"], "lpv")
    if "lpv" in pf["cm"] and oc >= 50 and lv / oc < 0.80:
      if lv == 0: sig_stop = True
      _add(iss, "blocker" if lv == 0 else "high", "LOW_CLICK_TO_LPV_CONNECT", pf["name"], f"LPV/Outbound {lv/oc*100:.1f}% ({int(lv)}/{int(oc)}).")

  distinct_plats = {f["plat"] for f in pfiles if f["plat"]}
  multi_plat = len(distinct_plats) >= 2
  by_plat_conv, by_plat_rev = defaultdict(float), defaultdict(float)
  for f in pfiles:
    pk = f["plat"] or f["name"]
    by_plat_conv[pk] += float(_ds(f["rows"], "conversions"))
    by_plat_rev[pk] += float(_ds(f["rows"], "conv_value"))

  recon = {"platform_conv": float(tc), "platform_rev": float(tr) if cur != "MIXED" else None}
  for lb, pv, bv, gc, bp_map in (
    ("conv", float(tc), backend_conv, "RECONCILIATION_GAP", by_plat_conv),
    ("rev", float(tr) if cur != "MIXED" else 0.0, backend_rev, "RECONCILIATION_REV_GAP", by_plat_rev),
  ):
    if cur == "MIXED" and lb == "rev": continue
    if bv is not None and bv > 0 and pv == 0:
      sig_stop = True; recon[f"backend_{lb}"], recon[f"{lb}_ratio"] = bv, 0.0
      _add(iss, "blocker", "SIGNAL_STOP_TRACKING_OUTAGE", "reconciliation", f"{lb} platform=0 vs backend={bv:.1f} -> SIGNAL STOP.")
    elif bv is not None and bv == 0 and pv > 0:
      sig_stop = True; recon[f"backend_{lb}"], recon[f"{lb}_ratio"] = 0.0, None
      _add(iss, "blocker", "SIGNAL_STOP_PHANTOM_CONVERSIONS", "reconciliation", f"{lb} platform={pv:.1f} vs backend=0 -> SIGNAL STOP.")
    elif bv and bv > 0 and pv > 0:
      rt = pv / bv; recon[f"backend_{lb}"], recon[f"{lb}_ratio"] = bv, round(rt, 3)
      single_over = [k for k, v in bp_map.items() if v / bv > 1.5]
      if rt < 0.75:
        sig_stop = True; _add(iss, "blocker", "SIGNAL_STOP_TRACKING_OUTAGE", "reconciliation", f"{lb} severe under-count {pv:.1f} vs {bv:.1f} ({rt:.2f}x) -> SIGNAL STOP.")
      elif (rt > 1.5 and not multi_plat) or single_over:
        sig_stop = True
        who = f" (platform(s) >1.5x: {','.join(sorted(single_over))})" if (multi_plat and single_over) else ""
        _add(iss, "blocker", "SIGNAL_STOP_DOUBLE_COUNT", "reconciliation", f"{lb} {pv:.1f} vs {bv:.1f} ({rt:.2f}x){who} -> SIGNAL STOP.")
      elif rt > 1.5 and multi_plat:
        _add(iss, "high", gc, "reconciliation", f"Multi-platform summed {lb} is {rt:.2f}x backend ({pv:.1f} vs {bv:.1f}); separate cross-channel overlap from single-platform duplication.")
      elif abs(rt - 1.0) > 0.02: _add(iss, "high", gc, "reconciliation", f"{lb} diverges {(rt-1)*100:+.1f}%.")

  _MACRO_CONV = C(r"(?i)(?:purchase|order|sale|transaction|checkout[\s_-]*complete|lead|submit|demo|sign[\s_-]*up|booked)")
  _MICRO_CONV = C(r"(?i)(?:page[\s_-]*view|add[\s_-]*to[\s_-]*cart|begin[\s_-]*checkout|view[\s_-]*content|scroll|button[\s_-]*click|session[\s_-]*start)")
  for pf in by_r["conversions"]:
    act_rows = [r for r in pf["rows"] if not re.search(r"(?i)paused|removed|disabled|inactive", r.get("status", ""))]
    all_prim = [r.get("conv_action", "") for r in act_rows if re.search(r"(?i)primary|^yes$", r.get("action_goal", "").strip())]
    macro_prim = [a for a in all_prim if _MACRO_CONV.search(a)]
    micro_prim = [a for a in all_prim if _MICRO_CONV.search(a) and not _MACRO_CONV.search(a)]
    if act_rows and not all_prim:
      sig_stop = True; _add(iss, "blocker", "SIGNAL_STOP_NO_PRIMARY_CONVERSION", pf["name"], "Zero active Primary conversion actions.")
    if len(macro_prim) > 1:
      sig_stop = True; _add(iss, "blocker", "SIGNAL_STOP_DOUBLE_COUNT", pf["name"], f"Duplicate Primary: {','.join(macro_prim)}.")
    if micro_prim:
      sig_stop = True; _add(iss, "blocker", "SIGNAL_STOP_MICRO_CONVERSION_PRIMARY", pf["name"], f"Micro-conversion(s) set as Primary: {','.join(micro_prim)}.")

  hid_st, ng_w, cannib = None, [], []
  if by_r["search_terms"] and cur != "MIXED":
    st_r = _rows(by_r["search_terms"]); vis = _ds(st_r, "spend"); oth = sum((pf["other_st"] for pf in by_r["search_terms"]), D0)
    st_camps = {r.get("campaign", "").lower() for r in st_r if r.get("campaign")}
    if st_camps:
      cmp_match = [r for r in _rows(by_r["campaigns"]) if r.get("campaign", "").lower() in st_camps]
      csp = _ds(cmp_match, "spend") if cmp_match else D0
    else:
      cmp_non_meta = [r for f in by_r["campaigns"] if f["plat"] not in ("meta", "linkedin", "tiktok") for r in f["rows"]]
      csp = _ds(cmp_non_meta, "spend")
    den = csp if (csp >= vis + oth and csp > 0) else (vis + oth); hid = max(oth, den - vis) if den > 0 else D0; sh = float(hid / den) if den > 0 else 0.0
    hid_st = {"visible_spend": float(vis), "hidden_spend": float(hid), "hidden_share_pct": r2(sh * 100)}
    if sh > 0.30: _add(iss, "high", "HIDDEN_SEARCH_TERMS", "search_terms", f"Hidden search terms={sh*100:.1f}%.")
    if not sig_stop:
      ngs, ngc, ngn, btm = defaultdict(lambda: D0), defaultdict(lambda: D0), defaultdict(int), defaultdict(lambda: defaultdict(lambda: [D0, D0]))
      for r in st_r:
        tks, sp, cv = _nkw(r.get("search_term", "")), _d(r, "spend"), _d(r, "conversions")
        if tk := " ".join(tks): g = f"{r.get('campaign','')}|{r.get('ad_group','')}"; btm[tk][g][0] += sp; btm[tk][g][1] += cv
        if tcpa:
          for n in (1, 2, 3):
            for i in range(len(tks) - n + 1):
              g = " ".join(tks[i:i+n])
              if n > 1 or g not in STOP: ngs[g] += sp; ngc[g] += cv; ngn[g] += 1
      if tcpa:
        for g, sp in sorted(ngs.items(), key=lambda kv: kv[1], reverse=True):
          if ngc[g] == 0 and (m := float(sp) / tcpa) >= 2.0:
            ng_w.append({"ngram": g, "spend": float(sp), "tcpa_multiple": r2(m), "term_count": ngn[g]})
            if len(ng_w) <= 10: _add(iss, "high" if m >= 3 else "medium", "NGRAM_WASTE_3X" if m >= 3 else "NGRAM_WASTE_2X", f"ngram:{g}", f"0-conv '{g}' {float(sp):.2f} {cur} ({m:.2f}x).")
      for tk, gm in btm.items():
        if len(cvg := sorted(((g, float(v[0]), float(v[0] / v[1])) for g, v in gm.items() if v[0] > 0 and v[1] > 0), key=lambda x: x[2])) >= 2:
          b = cvg[0]
          for w in cvg[1:]:
            if w[2] > b[2] * 1.15:
              ov = w[1] * (1.0 - b[2] / w[2])
              cannib.append({"search_term": tk, "better": b[0], "cpa_better": r2(b[2]), "worse": w[0], "cpa_worse": r2(w[2]), "overlap_cost": r2(ov)})
              _add(iss, "medium", "KEYWORD_CANNIBALIZATION", tk, f"'{tk}' overlap {ov:.2f} {cur}.")

  neg_c, br_p = [], []
  if by_r["negatives"] and by_r["keywords"]:
    apos = [(pf["plat"], r) for pf in by_r["keywords"] for r in pf["rows"] if not re.search(r"(?i)paused|removed|disabled|inactive", r.get("status", ""))]
    bt = [_nkw(r.get("keyword", "")) for _, r in apos if BR_RE.search(r.get("campaign", "")) and not NB_RE.search(r.get("campaign", ""))]
    seen_br = set()
    for npf in by_r["negatives"]:
      nplat = npf["plat"]
      for nr in npf["rows"]:
        if re.search(r"(?i)paused|removed|disabled|inactive", nr.get("status", "")): continue
        nraw = nr.get("negative") or nr.get("keyword") or ""; nt = _nkw(nraw)
        ncl = re.sub(r"^-\s*", "", nraw.strip())
        nmt = _norm_match(nr.get("match_type")) if nr.get("match_type") else ("exact" if ncl.startswith("[") else ("phrase" if ncl.startswith('"') else "broad"))
        nlvl = re.sub(r"[\s-]+", "_", (nr.get("level") or ("ad_group" if nr.get("ad_group") else ("campaign" if nr.get("campaign") else "account"))).strip().lower())
        nc, na = nr.get("campaign", ""), nr.get("ad_group", "")
        for pplat, pr in apos:
          if nplat and pplat and nplat != pplat: continue
          pc, pa, pt = pr.get("campaign", ""), pr.get("ad_group", ""), _nkw(pr.get("keyword", ""))
          if not _hit(nt, nmt, pt): continue
          in_s = nlvl in ("account", "shared_list", "pmax_list", "brand_exclusion") or (nlvl == "campaign" and nc.lower() == pc.lower()) or (nlvl == "ad_group" and nc.lower() == pc.lower() and na.lower() == pa.lower())
          if NB_RE.search(nc) and any(_hit(nt, nmt, b) for b in bt) and not in_s:
            brk = (nraw, nc)
            if brk not in seen_br:
              seen_br.add(brk); br_p.append({"negative": nraw, "campaign": nc}); _add(iss, "info", "BRAND_ROUTER_PROTECTED", nc or "negatives", f"'{nraw}' protects brand routing.")
            continue
          if in_s:
            if NB_RE.search(nc) and NB_RE.search(pc) and any(_hit(nt, nmt, b) for b in bt) and any(_hit(b, "phrase", pt) for b in bt):
              brk = (nraw, nc)
              if brk not in seen_br:
                seen_br.add(brk); br_p.append({"negative": nraw, "campaign": nc}); _add(iss, "info", "BRAND_ROUTER_PROTECTED", nc or "negatives", f"'{nraw}' protects brand routing.")
              continue
            neg_c.append({"negative": nraw, "match_type": nmt, "level": nlvl, "blocked": pr.get("keyword", ""), "campaign": pc, "ad_group": pa})
            _add(iss, "high", "NEGATIVE_KEYWORD_CONFLICT", f"{pc}/{pa}", f"{nlvl} '{nraw}' ({nmt}) blocks '{pr.get('keyword','')}'.")

  sku_b = None
  if by_r["shopping_skus"] and not sig_stop and cur != "MIXED":
    cnt = {"Hero": 0, "Sidekick": 0, "Villain": 0, "Zombie": 0}; vs = ss = Decimal(0); tr_t = float(tr / ts) if (ts > 0 and tr > 0) else 2.5
    for r in _rows(by_r["shopping_skus"]):
      sp, rv, cv, im, cl = _d(r, "spend"), _d(r, "conv_value"), _d(r, "conversions"), _f(r, "impressions"), _f(r, "clicks")
      ss += sp; ro = float(rv / sp) if sp > 0 else 0.0
      if (im < 100 or cl < 5) and cv == 0: cnt["Zombie"] += 1
      elif cv > 0 and ro >= tr_t: cnt["Hero"] += 1
      elif cv > 0 and ro >= tr_t * 0.7: cnt["Sidekick"] += 1
      else: cnt["Villain"] += 1; vs += sp
    sku_b = cnt; tot_sk = sum(cnt.values())
    if ss > 0 and float(vs / ss) > 0.25: _add(iss, "high", "SHOPPING_VILLAIN_BLEED", "shopping_skus", f"Villains {float(vs/ss)*100:.1f}%.")
    if tot_sk >= 10 and cnt["Zombie"] / tot_sk > 0.40: _add(iss, "medium", "SHOPPING_ZOMBIE_SHARE", "shopping_skus", f"{cnt['Zombie']}/{tot_sk} Zombies.")

  ti = te = tis = 0.0
  cens_is = sum(f["censored_is"] for f in by_r["campaigns"])
  for r in _rows(by_r["campaigns"]):
    if (im := _f(r, "impressions")) > 0 and 0 < (sis := _f(r, "search_is")) <= 1.0: ti += im; te += im / sis; tis += _f(r, "spend")
  search_is = {"weighted_search_is_pct": r2(ti / te * 100), "is_demand_ceiling": r2(tis / (ti / te)), **({"censored_rows": cens_is} if cens_is else {})} if te > 0 else None

  meta_d = {}
  if len(inds := {r["result_indicator"] for r in _rows(files) if r.get("result_indicator")}) > 1: _add(iss, "high", "META_MIXED_RESULT_INDICATOR", "meta", f"Mixed indicators ({','.join(sorted(inds))}).")
  for pf in files:
    if "clicks" in pf["cm"] and not ({"outbound_clicks", "link_clicks"} & set(pf["cm"])) and pf["role"] in ("meta_daily", "meta_breakdowns"): _add(iss, "medium", "META_BARE_CLICKS_AMBIGUOUS", pf["name"], "Bare 'Clicks' ambiguous.")
    c7, c71, c1v, pf_c = _fs(pf["rows"], "conv_7dc"), _fs(pf["rows"], "conv_7dc1dv"), _fs(pf["rows"], "conv_1dv"), _fs(pf["rows"], "conversions")
    c_den = pf_c if pf_c > 0 else (float(tc) if pf["plat"] == "meta" and not multi_plat else 0.0)
    vts = ((c71 - c7) / c71) if ("conv_7dc" in pf["cm"] and "conv_7dc1dv" in pf["cm"] and c71 > 0 and c7 >= 0) else ((c1v / c_den) if (c1v > 0 and c_den > 0) else None)
    if vts is not None:
      meta_d["view_through_share_pct"] = r2(vts * 100)
      sp_pf = _fs(pf["rows"], "spend")
      cpa_7dc = (sp_pf / c7) if (sp_pf > 0 and c7 > 0) else None
      if vts > 0.30:
        sev_vt = "blocker" if (vts >= 0.40 or (tcpa and cpa_7dc and cpa_7dc > tcpa)) else "high"
        _add(iss, sev_vt, "META_VIEW_THROUGH_INFLATION", pf["name"], f"1dv share {vts*100:.1f}% (>30%){f'; 7d-click CPA {cpa_7dc:.2f}' if cpa_7dc else ''}.")

  if by_r["meta_daily"]:
    mr = _rows(by_r["meta_daily"]); dated = sorted(((d, r) for r in mr if (d := _idate(r.get("date", "")))), key=lambda x: x[0]); ud = sorted({d for d, _ in dated})
    if len(ud) >= 14:
      def _aw(wr):
        sp, im, cv = _fs(wr, "spend"), _fs(wr, "impressions"), _fs(wr, "conversions")
        cl = sum(float(x.get("outbound_clicks") or x.get("link_clicks") or x.get("clicks") or 0) for x in wr)
        return (sp / im * 1000 if im else 0, cl / im if im else 0, cv / cl if cl else 0, sp / cv if cv else 0)
      p_cpm, p_ctr, p_cvr, p_cpa = _aw([r for d, r in dated if d in set(ud[-14:-7])])
      c_cpm, c_ctr, c_cvr, c_cpa = _aw([r for d, r in dated if d in set(ud[-7:])])
      if p_cpm > 0 and c_cpm > 0 and p_cpa > 0 and c_cpa > 0:
        ia = c_cpm / p_cpm; dc = c_cpa / ia; dfc = (dc / p_cpa - 1) * 100
        lmdi = calc_decompose(p_cpa, p_cpm, p_ctr, p_cvr, c_cpa, c_cpm, c_ctr, c_cvr) if (p_ctr > 0 and c_ctr > 0 and p_cvr > 0 and c_cvr > 0) else None
        meta_d["non_overlapping_fatigue"] = {"i_acct": round(ia, 3), "cpa_prev_7d": r2(p_cpa), "cpa_curr_7d": r2(c_cpa), "cpa_deflated": r2(dc), "deflated_cpa_change_pct": r2(dfc), "lmdi": lmdi}
        if ia >= 1.25 and abs(dfc) < 15: _add(iss, "high", "META_MACRO_AUCTION_SHOCK_NOT_FATIGUE", "meta_daily", f"Macro CPM shock {(ia-1)*100:+.1f}% explains CPA rise (deflated CPA {dfc:+.1f}%); do NOT pause creative.")
        elif dfc >= 20 and p_ctr > 0 and c_ctr < p_ctr * 0.85: _add(iss, "high", "META_TRUE_CREATIVE_FATIGUE", "meta_daily", f"Deflated CPA {dfc:+.1f}% + CTR decay.")
    for r in mr:
      if all(r.get(k) for k in ("peak_cpa", "curr_cpa", "peak_cpm", "curr_cpm")):
        ia = float((r.get("acct_curr_cpm") or r["curr_cpm"]) / (r.get("acct_peak_cpm") or r["peak_cpm"]))
        if (dfc := (float(r["curr_cpa"]) / ia / float(r["peak_cpa"]) - 1) * 100) >= 20 and (float(r["curr_cpm"] / r["peak_cpm"]) - ia) > 0: _add(iss, "high", "META_TRUE_CREATIVE_FATIGUE", r.get("ad_name") or "meta_ad", f"Deflated CPA {dfc:+.1f}%.")
    ads_a = {r["ad_name"] for r in mr if r.get("ad_name") and not re.search(r"(?i)paused|removed|disabled|inactive|archived", r.get("status", "")) and (_f(r, "spend") > 0 or _f(r, "impressions") > 0 or not r.get("status"))}
    if ads_a and tcpa and ud:
      ceil = int((_fs(mr, "spend") / len(ud) * 14) // (2 * tcpa)); meta_d["ad_count_ceiling"] = {"active_ads": len(ads_a), "ceiling": ceil}
      if len(ads_a) > max(1, ceil): _add(iss, "medium", "META_AD_COUNT_CEILING", "meta_daily", f"{len(ads_a)} ads > ceiling ({ceil}).")

  if by_r["meta_breakdowns"]:
    bsl = defaultdict(list)
    for r in _rows(by_r["meta_breakdowns"]): bsl[r.get("placement", "unknown")].append(r)
    if len(bsl) >= 2:
      ss = {sl: {"spend": r2(sp := _fs(sr, "spend")), "conv": r2(cv := _fs(sr, "conversions")), "avg_cpa": r2(sp / cv) if cv else None} for sl, sr in bsl.items()}
      bcpa = r2(sum(v["spend"] for v in ss.values()) / tcb) if (tcb := sum(v["conv"] for v in ss.values())) else None
      meta_d["breakdown_guard"] = {"blended_cpa": bcpa, "slices": ss}
      _add(iss, "info", "META_BREAKDOWN_EFFECT_GUARD", "meta_breakdowns", f"Blended={bcpa}; do not pause higher-avg-CPA slice blindly.")

  net_b = None
  non_meta_pl = [r for pf in files if pf["role"] != "meta_breakdowns" and "placement" in pf["cm"] for r in pf["rows"] if r.get("placement")]
  if non_meta_pl:
    nsl = defaultdict(list)
    for r in non_meta_pl: nsl[r["placement"]].append(r)
    if len(nsl) >= 2:
      ss = {sl: {"spend": r2(sp := _fs(sr, "spend")), "conv": r2(cv := _fs(sr, "conversions")), "avg_cpa": r2(sp / cv) if cv else None} for sl, sr in nsl.items()}
      owned = [v["avg_cpa"] for k, v in ss.items() if v["avg_cpa"] and not re.search(r"(?i)(?:partner|syndicat|audience\s+network|display|pangle)", k)]
      base_cpa = min(owned) if owned else None
      net_b = {"slices": ss}
      if base_cpa:
        for k, v in ss.items():
          if re.search(r"(?i)(?:partner|syndicat|audience\s+network|pangle)", k) and v["avg_cpa"] and v["avg_cpa"] >= base_cpa * 1.5:
            _add(iss, "high", "SEARCH_PARTNER_BLEED", k, f"Partner CPA {v['avg_cpa']} is {v['avg_cpa']/base_cpa:.2f}x owned baseline ({base_cpa}).")

  kita = None
  pr_p = [r for r in prows if r.get("period")]
  pers_ord = list(dict.fromkeys(r["period"] for r in pr_p))
  if len(pers_ord) == 2:
    pl0, pl1 = pers_ord[0].lower(), pers_ord[1].lower()
    _PAIRS = {("before", "after"), ("pre", "post"), ("prior", "current"), ("prev", "curr"), ("previous", "current"), ("baseline", "test"), ("old", "new")}
    if (pl1, pl0) in _PAIRS: pers = [pers_ord[1], pers_ord[0]]
    elif (pl0, pl1) in _PAIRS: pers = pers_ord
    elif _idate(pers_ord[0]) and _idate(pers_ord[1]): pers = sorted(pers_ord, key=_idate)
    else: pers = pers_ord
    bs = defaultdict(lambda: {k: 0.0 for k in ("spend0", "conv0", "rev0", "spend1", "conv1", "rev1")})
    for r in pr_p:
      sx, sg = ("0" if r["period"] == pers[0] else "1"), (r.get("campaign") or r.get("placement") or "all")
      for dst, src in (("spend", "spend"), ("conv", "conversions"), ("rev", "conv_value")): bs[sg][dst + sx] += _f(r, src)
    if len(segs := list(bs.values())) >= 2:
      kita = {"cpa_conv_weighted": kitagawa_decompose(segs, "cpa")}
      if sum(s["rev0"] for s in segs) > 0 and sum(s["rev1"] for s in segs) > 0: kita["roas_spend_weighted"] = kitagawa_decompose(segs, "roas")
      if kita["cpa_conv_weighted"].get("simpsons_paradox_detected"): _add(iss, "medium", "SIMPSONS_PARADOX_MIX_SHIFT", "campaigns", "Simpson's Paradox mix shift.")

  ga4_d = None
  if by_r["ga4_traffic"]:
    gr = _rows(by_r["ga4_traffic"]); tsg = _fs(gr, "sessions")
    wv = sum(_f(r, "sessions") for r in gr if "android webview" in r.get("browser", "").lower())
    nt = sum(_f(r, "sessions") for r in gr if r.get("hour") is not None and 1 <= int(r["hour"]) <= 4)
    _nup = lambda r: (v / 100.0 if (v := _f(r, "new_users_pct")) > 1.0 else v)
    br = [r for r in gr if _nup(r) >= 0.98 and r.get("avg_engagement") is not None and _f(r, "avg_engagement") < 10 and r.get("pages_per_session") is not None and _f(r, "pages_per_session") <= 1.05]
    ga4_d = {"total_sessions": round(tsg, 1), "android_webview_share_pct": r2(wv / tsg * 100) if tsg else 0.0, "night_1_to_4am_share_pct": r2(nt / tsg * 100) if tsg else 0.0, "compound_bot_cluster_rows": len(br)}
    if tsg and wv / tsg > 0.5: _add(iss, "high", "GA4_BOT_ANDROID_WEBVIEW", "ga4_traffic", f"WebView {wv/tsg*100:.1f}%.")
    if tsg and nt / tsg > 0.2: _add(iss, "high", "GA4_BOT_OFFHOURS_SURGE", "ga4_traffic", f"1-4 AM {nt/tsg*100:.1f}%.")
    if br: _add(iss, "high", "GA4_BOT_COMPOUND_CLUSTER", "ga4_traffic", f"{len(br)} cluster row(s).")

  ph_d = None
  if by_r["phone_log"]:
    all_ph = _rows(by_r["phone_log"])
    ql = [r for r in all_ph if (r.get("call_duration") is None or _f(r, "call_duration") >= 30) and r.get("answered", "").strip().lower() not in ("missed", "no", "false", "0", "unanswered") and "missed" not in r.get("answered", "").lower()]
    bp = defaultdict(lambda: defaultdict(set))
    p_dates = defaultdict(list)
    for r in all_ph:
      pk = (r.get("period") or "all").lower()
      if dt := _idate(r.get("date", "")): p_dates[pk].append(dt)
    for r in ql:
      dt = _idate(r.get("date", ""))
      dkey = dt.isoformat() if dt else (r.get("date") or "u")
      bp[(r.get("period") or "all").lower()][dkey].add(r.get("caller") or str(id(r)))
    all_pks = sorted(set(bp) | set(p_dates))
    ph_d = {"qualified_calls_30s": len(ql), "periods": {k: sum(len(v) for v in bp.get(k, {}).values()) for k in all_pks}}
    if "pre" in bp and ("pause" in bp or "pause" in p_dates):
      def _daily_series(pk):
        dts = p_dates.get(pk)
        if dts and len(dts) >= 2:
          lo_d, hi_d = min(dts), max(dts)
          days = (hi_d - lo_d).days + 1
          return [len(bp.get(pk, {}).get((lo_d + timedelta(days=i)).isoformat(), ())) for i in range(days)]
        return [len(v) for v in bp.get(pk, {}).values()]
      pc, pac = _daily_series("pre"), _daily_series("pause")
      if len(pc) >= 2 and len(pac) >= 1:
        ph_d["pause_test"] = calc_pause_test(statistics.mean(pc), statistics.stdev(pc), len(pc) / 7, len(pac) / 7, pause_daily_mean=statistics.mean(pac))

  span = (max(dates) - min(dates)).days + 1 if dates else None
  imm_files = []
  for pf in pfiles:
    fd = [d for r in pf["rows"] if (d := _idate(r.get("date", "")))]
    if fd and (fs := (max(fd) - min(fd)).days + 1) < conversion_lag_days: imm_files.append((pf["name"], fs))
  if span is not None and span < conversion_lag_days: _add(iss, "medium", "CONVERSION_LAG_IMMATURE", "snapshot", f"Span {span}d<{conversion_lag_days}d.")
  elif imm_files:
    for fn, fs in imm_files: _add(iss, "medium", "CONVERSION_LAG_IMMATURE", fn, f"{fn} span {fs}d<{conversion_lag_days}d.")
  if 0 < float(tc) < 15: _add(iss, "medium", "LOW_SAMPLE_SIZE", "snapshot", f"{float(tc):.1f} convs (<15).")
  return {"files": [{"name": f["name"], "role": f["role"], "rows": len(f["rows"]), "eu_decimal": f["eu"], "summary_rows_stripped": f["stripped"]} for f in files], "files_excluded_from_totals": excluded_spend_files, "currency": cur, "signal_stop": sig_stop, "totals": {"spend": float(ts) if cur != "MIXED" else None, "conversions": float(tc), "conv_value": float(tr) if cur != "MIXED" else None, "implied_cpa": r2(icpa) if (icpa and cur != "MIXED") else None, "date_span_days": span}, "reconciliation": recon, "hidden_search_terms": hid_st, "ngram_waste_top10": ng_w[:10], "negative_conflicts": neg_c, "brand_routers_protected": br_p, "cannibalization": cannib, "shopping_sku_buckets": sku_b, "search_is": search_is, "meta": meta_d or None, "network_breakdown": net_b, "kitagawa": kita, "ga4": ga4_d, "phone_log": ph_d, "issues": iss, "summary": {**_sum_iss(iss), "signal_stop": sig_stop}}
