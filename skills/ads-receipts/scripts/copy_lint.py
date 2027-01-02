"""Zero-dependency ad copy limit, GA4 UTM/channel, compliance regex & OWASP CSV linter."""
import csv, json, re, urllib.parse
from pathlib import Path

SOC_SRC = set("fb ig facebook instagram tiktok linkedin pinterest reddit twitter x snapchat".split())
SRC_SRC = set("google bing yahoo baidu duckduckgo yandex ecosia naver".split())
SHP_SRC = set("amazon ebay etsy shopify walmart google_shopping".split())
VID_SRC = set("youtube vimeo dailymotion twitch".split())
DISP_MED = set("display banner expandable interstitial cpm".split())
PLAT_ALIASES = {
  "google": "google_rsa", "google_rsa": "google_rsa", "google-rsa": "google_rsa", "google_ads": "google_rsa", "google-ads": "google_rsa", "google_search": "google_rsa", "google-search": "google_rsa", "rsa": "google_rsa",
  "google_pmax": "google_pmax", "google-pmax": "google_pmax", "pmax": "google_pmax",
  "google_demand_gen": "google_demand_gen", "google-demand-gen": "google_demand_gen", "demand_gen": "google_demand_gen", "demand-gen": "google_demand_gen",
  "meta": "meta", "facebook": "meta", "fb": "meta", "instagram": "meta", "ig": "meta", "meta_ads": "meta", "meta-ads": "meta",
  "linkedin": "linkedin", "linkedin_ads": "linkedin", "linkedin-ads": "linkedin",
  "tiktok": "tiktok", "tiktok_ads": "tiktok", "tiktok-ads": "tiktok",
  "reddit": "reddit", "reddit_ads": "reddit", "reddit-ads": "reddit",
  "google_shopping": "google_shopping", "google-shopping": "google_shopping",
  "microsoft": "microsoft", "bing": "microsoft", "amazon": "amazon",
}
C = re.compile
PAID_RE, SHOP_RE, DKI_RE = C(r"^(.*cp.*|ppc|retargeting|paid.*)$"), C(r"^(.*(([^a-df-z]|^)shop|shopping).*)$"), C(r"(?i)\{keyword:([^}]*)\}")
_PA = r"(?:diabet(?:es|ic)|depress(?:ed|ion)|anxiet(?:y|ous)|adhd|cancer|bankrupt(?:cy)?|bad\s+credit|in\s+debt|overweight|acne|hearing\s+loss|infertil(?:ity|e)|criminal\s+record|physically\s+disabled|disabled\s+(?:veteran|person|worker|adult))"
C01_F, C01_R = C(rf"(?i)\b(?:you|your|you're|yourself)\b(?:\W+\w+){{0,4}}\W+\b{_PA}\b"), C(rf"(?i)\b{_PA}\b(?:\W+\w+){{0,4}}\W+\b(?:you|your|you're|yourself)\b")
C01_O, C01_X = C(r"(?i)\bother\s+(?:jewish|muslim|christian|gay|lgbtq\+?|trans(?:gender)?|black|hispanic|latino|latina|asian|disabled)\b"), C(r"(?i)\byour\s+account\s+(?:has\s+been\s+|is\s+)?disabled\b")
C02_D = C(r"(?i)\b(?:not\s+intended\s+to\s+(?:diagnose|treat|cure|prevent)(?:,\s*(?:treat|cure|prevent|or\s+prevent))*|does\s+not\s+(?:cure|treat|heal|prevent)|not\s+a\s+cure\s+for)\b")
C02_C = C(r"(?i)\b(?:cure[sd]?|heal[sd]?|eliminat(?:e|es|ed)|revers(?:e|es|ed))\b(?:\W+\w+){0,5}\W+\b(?:diabetes|herpes|thyroid|psoriasis|ebola|cancer|autism|alzheimer'?s|parkinson'?s|als|hiv)\b")
C03_T, C03_N = C(r"(?i)\bresults?\s+(?:are\s+)?not\s+typical\b"), C(r"(?i)\b(?:average|median|typical(?:ly)?)\b.{0,80}\d")
C03_B = C(r"(?i)\b(?:lose|gain|earn|make)\s+(?:\$\d[\d,.]*(?:\s*(?:k|m|dollars?))?|\d[\d,.]*\s*(?:lbs?|kg|pounds?|dollars?|%|k))\s+in\s+\d+\s+(?:days?|weeks?|months?)\b")
C03_Q, C03_G = C(r"(?i)\b(?:results?\s+vary|individual\s+results?|varies\s+by|typical\s+(?:results?|user|member|loss)|average\s+(?:results?|user|member|customer|loss)|with\s+diet|not\s+guaranteed)\b"), C(r"(?i)\b(?:guaranteed\s+(?:roi|income|returns?|profit|results?)|risk[- ]free\s+(?:returns?|profit|income)|100%\s+guaranteed\s+(?:profit|roi|income))\b")
C04_EX = C(r"(?i)\b(?:\d+(?:\.\d+)?%\s*apr|(?:no|zero)\s+interest|monthly\s+payments?|klarna|affirm|afterpay|pay\s+over\s+time|financing\s+available|credit\s+financing|loan|mortgage|bnpl)\b")
C04_MO = C(r"(?i)(?:^|(?<=\s))\$\d[\d,.]*(?:\s*/\s*mo(?:nth)?|\s+per\s+month)\b")
C05_A = C(r"(?i)(?:(?<!\w)#?ad\b(?!-(?:free|supported|hoc|block))|\badvert\b|\bpaid[- ]for\s+ad\b|\badvertisement\s+feature\b)")
C06_P, C06_S, C06_U = C(r"[!?]{2,}|[★☆✓✔➜➤🔥]{2,}"), C(r"\b(?:[A-Za-z]\s){3,}[A-Za-z]\b"), C(r"[\u00ad\u034f\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]")
C06_H = C(r"(?<!\d)(?:\+\d{1,3}[-.\s]?)?(?:\(\d{2,4}\)|\d{3})[-.\s]\d{3}[-.\s]\d{4}(?!\d)")
C06_F = C(r"(?i)\b(?:adults\s+only|no\s+children|no\s+kids|perfect\s+for\s+singles|singles\s+only|christian\s+neighborhood|young\s+professionals\s+only|under\s+35\s+only|native\s+english\s+speakers\s+only|no\s+section\s+8|bachelor\s+pad\s+only)\b")
# Restrict Greek mixed-script check to Latin-confusable Greek letters (exempting μ/µ/π/Ω SI/math symbols).
_CONFUSABLE_GRK = r"\u0391\u0392\u0395\u0396\u0397\u0399\u039a\u039c\u039d\u039f\u03a1\u03a4\u03a5\u03a7\u03b1\u03b5\u03b9\u03ba\u03bd\u03bf\u03c1\u03c4\u03c5\u03c7"
MIXED_SCRIPT_RE = C(rf"(?:[A-Za-z][\u0400-\u04FF{_CONFUSABLE_GRK}]|[\u0400-\u04FF{_CONFUSABLE_GRK}][A-Za-z])")
FORM_START = tuple("=+-@\t\r\n\uff1d\uff0b\uff0d\uff20")
_add = lambda iss, s, c, t, m: iss.append({"severity": s, "code": c, "target": t, "message": m})
_is_cjk = lambda ch: 0x3000 <= (c := ord(ch)) <= 0x9FFF or 0xF900 <= c <= 0xFAFF or 0xFF00 <= c <= 0xFFEF or 0xAC00 <= c <= 0xD7AF
google_char_len = lambda t: sum(2 if _is_cjk(ch) else 1 for ch in DKI_RE.sub(r"\1", t))
def owasp_csv_cell(v):
  s = "" if v is None else str(v)
  st = s.lstrip()
  return "\t" + s if (s and (s[0] in FORM_START or (st and st[0] in FORM_START))) else s
def _norm_plat(p, iss=None, tgt="platform"):
  raw = (p or "google_rsa").strip().lower()
  if raw in PLAT_ALIASES: return PLAT_ALIASES[raw]
  if iss is not None: _add(iss, "medium", "UNKNOWN_PLATFORM", tgt, f"Unrecognized platform '{p}'; limits/policy checks may be skipped.")
  return raw
def _norm_txt(t):
  return C06_U.sub("", t.replace("\u2018", "'").replace("\u2019", "'").replace("\u201c", '"').replace("\u201d", '"'))
def export_safe_csv(rows, out_path):
  cols = list(dict.fromkeys(k for r in rows for k in r)) if rows else []
  with Path(out_path).open("w", encoding="utf-8", newline="") as fh:
    w = csv.writer(fh, quoting=csv.QUOTE_ALL)
    if cols: w.writerow([owasp_csv_cell(c) for c in cols]); w.writerows([owasp_csv_cell(r.get(c, "")) for c in cols] for r in rows)
def simulate_ga4_channel(src, med, cmp):
  """GA4 Default Channel Grouping (case-sensitive regex parity for source/medium/campaign)."""
  s, m, c = src.strip(), med.strip(), cmp.strip(); paid = bool(PAID_RE.match(m))
  if "cross-network" in c: return "Cross-network"
  if paid and (s in SHP_SRC or SHOP_RE.match(c)): return "Paid Shopping"
  if paid and s in SRC_SRC: return "Paid Search"
  if paid and s in SOC_SRC: return "Paid Social"
  if paid and s in VID_SRC: return "Paid Video"
  if m in DISP_MED: return "Display"
  if paid: return "Paid Other"
  if s in SOC_SRC or m in ("social", "social-network", "social-media", "sm", "social network", "social media"): return "Organic Social"
  return "Organic Search" if s in SRC_SRC else "Unassigned"


def lint_url(url, platform, is_shopping=False):
  iss = []
  no_frag = url.split("#", 1)[0]
  if ("{lpurl}?" in no_frag and no_frag.count("?") >= 2) or re.search(r"https?://[^?]+\?[^#]*\?", no_frag): _add(iss, "blocker", "URL_DOUBLE_QUESTION_MARK", url, "Double '?' corrupts UTMs/click IDs.")
  if re.search(r"url=\{lpurl\}\?", no_frag, re.I): _add(iss, "blocker", "URL_UNESCAPED_LPURL_REDIRECT", url, "{lpurl} after redirect needs '%3F'.")
  pairs = urllib.parse.parse_qsl(urllib.parse.urlsplit(url).query, keep_blank_values=True)
  seen_q, qm = set(), {}
  for k, v in pairs:
    kl = k.lower()
    if kl.startswith("utm_") and kl in seen_q:
      _add(iss, "medium", "UTM_DUPLICATE_PARAM", url, f"Duplicate UTM parameter '{k}'.")
    seen_q.add(kl); qm[kl] = v
  src, med, cmp = qm.get("utm_source", ""), qm.get("utm_medium", ""), qm.get("utm_campaign", "")
  if miss := [k for k in ("utm_source", "utm_medium", "utm_campaign") if not qm.get(k)]: _add(iss, "high", "UTM_MISSING_REQUIRED", url, f"Missing: {','.join(miss)}.")
  for k in ("utm_source", "utm_medium", "utm_campaign"):
    bare = re.sub(r"\{\{[^}]+\}\}|\{[^}]+\}", "", qm.get(k, ""))
    if bare and (any(c.isupper() for c in bare) or any(c.isspace() for c in bare)): _add(iss, "high", "UTM_CASE_OR_WHITESPACE", url, f"{k} case/space.")
  if "{{site_source_name}}" in src: _add(iss, "blocker", "UTM_META_SITE_SOURCE_NAME", url, "{{site_source_name}} drops msg/an/th from GA4 Social -> Paid Other.")
  elif src.lower() == "meta": _add(iss, "high", "UTM_META_UNRECOGNIZED_SOURCE", url, "utm_source=meta absent from GA4 Social.")
  # Case-sensitive GA4 regex checks matching simulate_ga4_channel
  if med and not PAID_RE.match(med.strip()) and med.strip() not in DISP_MED: _add(iss, "blocker", "UTM_MEDIUM_FAILS_GA4_PAID_REGEX", url, f"utm_medium='{med}' fails GA4 Paid regex.")
  if cmp and "cross-network" in cmp.strip() and "pmax" not in platform.lower(): _add(iss, "high", "UTM_GA4_CROSS_NETWORK_HIJACK", url, f"utm_campaign='{cmp}' hijacks Cross-network.")
  if cmp and not is_shopping and SHOP_RE.match(cmp.strip()): _add(iss, "blocker", "UTM_GA4_PAID_SHOPPING_HIJACK", url, f"utm_campaign='{cmp}' hijacks Paid Shopping.")
  return {"url": url, "utm_source": src, "utm_medium": med, "utm_campaign": cmp, "ga4_channel": simulate_ga4_channel(src, med, cmp) if (src or med) else "Unknown"}, iss


def _lint_compliance(txt, aid, plat, vert, geo, fmt, sac, iss):
  if not txt.strip(): return
  p, v, g = plat.lower(), vert.lower().replace("-", "_"), geo.upper()
  ntxt = _norm_txt(txt)
  if p == "meta" and (C01_F.search(cl := C01_X.sub("", ntxt)) or C01_R.search(cl) or C01_O.search(cl)): _add(iss, "blocker", "COPY-01_META_PERSONAL_ATTRIBUTES", aid, "Meta Personal Attributes.")
  if C02_C.search(C02_D.sub("", ntxt)): _add(iss, "blocker", "COPY-02_INCURABLE_CURE_CLAIM", aid, "Incurable cure claim.")
  if C03_T.search(ntxt) and not C03_N.search(ntxt): _add(iss, "high", "COPY-03_FTC_TYPICALITY", aid, "Missing numeric typicality.")
  if v in ("health", "finance", "bizopp", "fitness", "supplements", "") and C03_B.search(ntxt) and not C03_Q.search(ntxt): _add(iss, "blocker" if p in ("meta", "tiktok") else "high", "COPY-03_TIMEBOUND_OUTCOME", aid, "Unqualified time-bound claim.")
  if C03_G.search(ntxt): _add(iss, "blocker", "COPY-03_GUARANTEED_ROI", aid, "Guaranteed ROI/income.")
  if p == "meta" and g in ("US", "USA", "") and "FINANCIAL_PRODUCTS_SERVICES" not in sac and (C04_EX.search(ntxt) or (v != "b2b_saas" and C04_MO.search(ntxt))): _add(iss, "blocker", "COPY-04_UNFLAGGED_FIN_SAC", aid, "Unflagged US Meta Financial SAC.")
  if g in ("GB", "UK") and fmt.lower() in ("native", "advertorial", "influencer_ugc", "spark_ad", "partnership_ad") and not C05_A.search(ntxt[:25]): _add(iss, "blocker", "COPY-05_UK_ASA_AD_PREFIX", aid, "UK native/UGC missing 'Ad' in first 25 chars.")
  for rx, sev, cd, msg, src in (
    (C06_F, "blocker", "COPY-06_FAIR_HOUSING_SAC", "Fair Housing/SAC.", ntxt),
    (C06_S, "blocker", "COPY-06_OBFUSCATION", "Spaced obfuscation.", ntxt),
    (C06_U, "blocker", "COPY-06_OBFUSCATION", "Stealth Unicode/soft hyphen.", txt),
    (MIXED_SCRIPT_RE, "blocker", "COPY-06_OBFUSCATION", "Mixed-script homoglyph obfuscation.", txt),
    (C06_P, "medium", "COPY-06_EDITORIAL_PUNCT", "Punctuation/emoji spam.", ntxt),
  ):
    if rx.search(src): _add(iss, sev, cd, aid, msg)
  if p.startswith("google") and C06_H.search(ntxt): _add(iss, "high", "COPY-06_PHONE_IN_GOOGLE_TEXT", aid, "Phone in Google ad text.")


def _chk(items, mx, code, pfx, aid, iss):
  for i, s in enumerate(items, 1):
    if (n := google_char_len(s)) > mx: _add(iss, "blocker", code, f"{aid}#{pfx}{i}", f"Len {n}>{mx}.")
def _tier(val, tgt, tiers, iss):
  n = len(val)
  for lim, sev, code in tiers:
    if n > lim: _add(iss, sev, code, tgt, f"Len {n}>{lim}."); return
_tx = lambda x: str(x.get("text", "")) if isinstance(x, dict) else str(x)
def _lint_limits(ad, aid, plat, iss, def_fmt=""):
  p, gl = plat.lower(), lambda k, s: ad.get(k) or ([ad[s]] if ad.get(s) else [])
  rhs = gl("headlines", "headline"); hs, lhs, ds = [_tx(x) for x in rhs], [_tx(x) for x in gl("long_headlines", "long_headline")], [_tx(x) for x in gl("descriptions", "description")]
  pts, pri, biz, dn, pins = ad.get("paths") or [], ad.get("primary_text") or ad.get("intro") or ad.get("caption") or "", ad.get("business_name") or "", ad.get("display_name") or "", dict(ad.get("pins") or {})
  for i, x in enumerate(rhs, 1):
    if isinstance(x, dict) and x.get("pin"): pins[f"h{i}"] = f"H{x['pin']}" if str(x["pin"]).isdigit() else str(x["pin"])
  if p in ("google", "google_rsa", "rsa", "microsoft"):
    if not (3 <= len(hs) <= 15): _add(iss, "high", "RSA_HEADLINE_COUNT", aid, f"H={len(hs)} (3-15).")
    if not (2 <= len(ds) <= 4): _add(iss, "high", "RSA_DESC_COUNT", aid, f"D={len(ds)} (2-4).")
    _chk(hs, 30, "RSA_HEADLINE_LIMIT", "H", aid, iss); _chk(ds, 90, "RSA_DESC_LIMIT", "D", aid, iss); _chk(pts[:2], 15, "RSA_PATH_LIMIT", "P", aid, iss)
    if pins:
      sc = {}
      for sl in pins.values():
        s = f"H{sl}" if str(sl).isdigit() else str(sl).upper()
        sc[s] = sc.get(s, 0) + 1
      if {"H1", "H2", "H3"}.issubset(sc) and all(sc[k] == 1 for k in ("H1", "H2", "H3")): _add(iss, "medium", "RSA_FULL_PINNING_PENALTY", aid, "Full pinning H1-H3.")
  elif p in ("google_pmax", "pmax"):
    if hs and not any(google_char_len(h) <= 15 for h in hs): _add(iss, "blocker", "PMAX_MISSING_SHORT_HEADLINE", aid, "Need H<=15.")
    if ds and not any(google_char_len(d) <= 60 for d in ds): _add(iss, "blocker", "PMAX_MISSING_SHORT_DESC", aid, "Need D<=60.")
    _chk(hs, 30, "PMAX_HEADLINE_LIMIT", "H", aid, iss); _chk(lhs, 90, "PMAX_LONG_H_LIMIT", "LH", aid, iss); _chk(ds, 90, "PMAX_DESC_LIMIT", "D", aid, iss)
    if biz and google_char_len(biz) > 25: _add(iss, "blocker", "PMAX_BIZ_NAME_LIMIT", aid, "Biz>25.")
  elif p in ("google_demand_gen", "demand_gen"):
    if hs and not any(google_char_len(h) <= 30 for h in hs): _add(iss, "blocker", "DEMAND_GEN_NO_30_CHAR_HEADLINE", aid, "Need H<=30 (blocks Display).")
    _chk(hs, 40, "DEMAND_GEN_HEADLINE_LIMIT", "H", aid, iss); _chk(ds, 90, "DEMAND_GEN_DESC_LIMIT", "D", aid, iss)
    if biz and google_char_len(biz) > 25: _add(iss, "blocker", "DEMAND_GEN_BIZ_LIMIT", aid, "Biz>25.")
  elif p == "meta":
    _tier(pri, aid, ((1024, "blocker", "META_PRIMARY_API_CAP"), (125, "low", "META_FEED_TRUNCATION"), (40, "info", "META_REELS_TRUNCATION")), iss)
    for i, h in enumerate(hs, 1): _tier(h, f"{aid}#H{i}", ((255, "blocker", "META_HEADLINE_API_CAP"), (40, "low", "META_HEADLINE_TRUNCATION"), (27, "info", "META_FB_HEADLINE_TRUNCATION")), iss)
  elif p == "linkedin":
    _tier(pri, aid, ((3000, "blocker", "LINKEDIN_INTRO_MAX"), (600, "medium", "LINKEDIN_INTRO_WARN"), (150, "info", "LINKEDIN_INTRO_FOLD")), iss)
    for i, h in enumerate(hs, 1): _tier(h, f"{aid}#H{i}", ((200, "blocker", "LINKEDIN_HEADLINE_MAX"), (70, "low", "LINKEDIN_HEADLINE_FOLD")), iss)
  elif p == "tiktok":
    if dn and not (2 <= len(dn) <= (10 if any(_is_cjk(c) for c in dn) else 20)): _add(iss, "blocker", "TIKTOK_DISPLAY_NAME_LIMIT", aid, f"Display={len(dn)}.")
    if google_char_len(pri) > 100: _add(iss, "blocker", "TIKTOK_CAPTION_LIMIT", aid, f"Caption {google_char_len(pri)}>100.")
    if (ad.get("format") or def_fmt or "").lower() not in ("spark", "spark_ad") and re.search(r"(https?://|[@#]\w+)", pri): _add(iss, "high", "TIKTOK_INFEED_DISALLOWED_TOKEN", aid, "No URL/@/#.")
  elif p == "reddit":
    for i, h in enumerate(hs, 1): _tier(h, f"{aid}#H{i}", ((300, "blocker", "REDDIT_HEADLINE_MAX"), (80, "info", "REDDIT_MOBILE_HEADLINE_WARN")), iss)
  elif p in ("google_shopping", "amazon"):
    _add(iss, "info", "LIMITS_NOT_APPLICABLE", aid, f"Platform '{p}' uses feed/SKU specs; copy character caps not applied.")


def lint_copy_file(path, platform_override=None, vertical_override=None, export_safe_csv_path=None):
  p = Path(path)
  if not p.is_file(): return {"error": f"Not found: {path}"}
  iss = []
  ads, urls, dp, dv, dg, df, dsac = [], [], _norm_plat(platform_override, iss if platform_override else None, "cli"), (vertical_override or "").lower().replace("-", "_"), "US", "", []
  if p.suffix.lower() == ".csv":
    with p.open("r", encoding="utf-8-sig", newline="") as fh:
      for row in csv.DictReader(fh):
        n = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
        g = lambda *ks, d="": next((n[k] for k in ks if n.get(k)), d)
        sac_raw = g("sac", "special_ad_categories")
        ads.append({"id": g("id", "ad_id", d=f"row_{len(ads)+1}"), "platform": g("platform", d=dp), "vertical": g("vertical", d=dv), "geo": g("geo", d=dg), "format": g("format", d=df), "sac": [s.strip() for s in re.split(r"[|,;]", sac_raw) if s.strip()] if sac_raw else [], "headlines": [n[k] for k in n if k.startswith("headline") and n[k]], "descriptions": [n[k] for k in n if k.startswith("description") and n[k]], "primary_text": g("primary_text", "body", "caption", "intro"), "business_name": g("business_name"), "display_name": g("display_name"), "url": g("url", "final_url")})
  else:
    try: data = json.loads(p.read_text("utf-8-sig"))
    except json.JSONDecodeError as e: return {"error": f"Invalid JSON in {path}: {e}"}
    if isinstance(data, list): ads = data
    elif isinstance(data, dict):
      raw_dp = platform_override or data.get("platform") or dp
      dp = _norm_plat(raw_dp, iss if (not platform_override and data.get("platform")) else None, path)
      dv = (vertical_override or data.get("vertical") or dv).lower().replace("-", "_")
      dg, df, dsac, ads, urls = data.get("geo") or dg, data.get("format") or df, data.get("sac") or data.get("special_ad_categories") or [], data.get("ads") or [], data.get("urls") or []
  if isinstance(dsac, str): dsac = [dsac]
  ures, erows = [], []
  for i, ad in enumerate(ads, 1):
    aid = str(ad.get("id") or f"ad_{i}")
    raw_pl = platform_override or ad.get("platform") or dp
    pl = _norm_plat(raw_pl, iss if (not platform_override and ad.get("platform")) else None, aid)
    vt = (vertical_override or ad.get("vertical") or dv).lower().replace("-", "_")
    raw_sac = ad.get("sac") or ad.get("special_ad_categories") or dsac
    sac = {s.upper() for s in ([raw_sac] if isinstance(raw_sac, str) else raw_sac)}
    _lint_limits(ad, aid, pl, iss, df)
    parts = [str(ad[k]) for k in ("primary_text", "intro", "caption", "headline", "description") if ad.get(k)] + [_tx(x) for k in ("headlines", "long_headlines", "descriptions") if isinstance(ad.get(k), list) for x in ad[k]]
    _lint_compliance(" ".join(parts), aid, pl, vt, str(ad.get("geo") or ad.get("jurisdiction") or dg), str(ad.get("format") or df), sac, iss)
    if u := ad.get("url") or ad.get("final_url") or "": ur, ui = lint_url(u, pl, "shopping" in pl or bool(ad.get("is_shopping"))); ures.append(ur); iss.extend(ui)
    h0 = _tx((ad.get("headlines") or [ad.get("headline", "")])[0]) if (ad.get("headlines") or ad.get("headline")) else ""
    erows.append({"id": aid, "platform": pl, "headline": h0, "primary_text": ad.get("primary_text") or ad.get("caption") or ad.get("intro") or "", "url": u})
  for u in urls:
    us, is_s = (u["url"], bool(u.get("is_shopping"))) if isinstance(u, dict) else (str(u), False)
    ur, ui = lint_url(us, dp, is_s); ures.append(ur); iss.extend(ui)
  if export_safe_csv_path: export_safe_csv(erows, export_safe_csv_path)
  return {"source": path, "platform": dp, "ads_checked": len(ads), "urls_checked": len(ures), "url_channels": ures, "exported_safe_csv": export_safe_csv_path, "issues": iss, "summary": {"total_issues": len(iss), "blockers": sum(i["severity"] == "blocker" for i in iss), "high": sum(i["severity"] == "high" for i in iss)}}
