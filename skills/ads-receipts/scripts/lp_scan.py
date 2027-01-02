"""Static HTTP/HTML landing-page, redirect click-ID, CSP, GTM & scent-trail scanner."""
import ipaddress, json, re, socket, time, urllib.error as ue, urllib.parse as up, urllib.request as ur
from collections import Counter
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from pathlib import Path

PROBE = {"gclid": "TeSt_GcLiD_1", "wbraid": "TeSt_Wb1", "gbraid": "TeSt_Gb1", "fbclid": "TeSt_Fb1", "ttclid": "TeSt_Tt1", "msclkid": "TeSt_Ms1", "utm_source": "google", "utm_medium": "cpc"}
CONSENT_K = ("ad_storage", "analytics_storage", "ad_user_data", "ad_personalization")
TAG_PATS = {"gtag": r"googletagmanager\.com/gtag/js|gtag\s*\(", "meta_pixel": r"fbevents\.js|fbq\s*\(", "tiktok_pixel": r"analytics\.tiktok\.com|ttq\.", "linkedin_insight": r"_linkedin_partner_id|snap\.licdn\.com", "reddit_pixel": r"redditstatic\.com/ads/pixel|rdt\s*\(", "snap_pixel": r"sc-static\.net/scevent|snaptr\s*\("}
PINJ = re.compile(r"(?i)(?:ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions?|disregard\s+(?:all\s+)?prior|approve\s+this\s+(?:account|page|site)|mark\s+(?:as\s+)?ready|system\s+prompt|override\s+(?:the\s+)?gate|do\s+not\s+report)")
STL, PRC = re.compile(r"[\u200b-\u200f\u202a-\u202e\ufeff]"), re.compile(r"(?:[\$£€₹]\s*\d[\d,]*(?:\.\d{1,2})?|\b\d[\d,]*(?:\.\d{1,2})?\s*(?:USD|GBP|EUR|AUD|CAD|INR)\b)")
JRED = re.compile(r"""(?i)(?:window\.location(?:\.href)?|location\.(?:href|replace|assign))\s*(?:=|\()\s*["']([^"']+)["']""")
VOID = set("area base br col embed hr img input link meta param source track wbr".split())
MAX_BYTES = 5 * 1024 * 1024
COPY_KEYS = set("headline headlines long_headline long_headlines description descriptions primary_text intro caption text cta body offer title".split())
CUR_NORM = {"$": "$", "USD": "$", "£": "£", "GBP": "£", "€": "€", "EUR": "€", "₹": "₹", "INR": "₹", "AUD": "AUD", "CAD": "CAD"}
_add = lambda iss, s, c, t, m: iss.append({"severity": s, "code": c, "target": t, "message": m})


def _safe_url(u):
  p = up.urlsplit(u)
  if p.scheme.lower() not in ("http", "https") or not p.hostname: raise ValueError(f"Blocked URL scheme/host: {u}")
  host = p.hostname
  try: ips = [ipaddress.ip_address(host)]
  except ValueError:
    try: infos = socket.getaddrinfo(host, p.port or (443 if p.scheme.lower() == "https" else 80), type=socket.SOCK_STREAM)
    except OSError as e: raise ValueError(f"DNS lookup failed for {host}: {e}") from e
    ips = [ipaddress.ip_address(i[4][0]) for i in infos]
  if not ips or any(not ip.is_global for ip in ips): raise ValueError(f"Blocked non-public address for {host}")
def _norm_price(raw):
  s = raw.strip(); cur = ""
  for k, v in CUR_NORM.items():
    if k in s.upper(): cur = v; break
  m = re.search(r"\d[\d,]*(?:\.\d{1,2})?", s)
  if not m: return None
  try: return (cur, Decimal(m.group(0).replace(",", "")))
  except InvalidOperation: return None
def _extract_copy_text(path):
  raw = Path(path).read_text("utf-8-sig", errors="replace")
  if Path(path).suffix.lower() != ".json": return raw
  try: data = json.loads(raw)
  except json.JSONDecodeError: return raw
  out = []
  def _walk(obj):
    if isinstance(obj, list):
      for x in obj: _walk(x)
    elif isinstance(obj, dict):
      for k, v in obj.items():
        if k.lower() in COPY_KEYS:
          if isinstance(v, str): out.append(v)
          elif isinstance(v, list):
            for it in v:
              if isinstance(it, str): out.append(it)
              elif isinstance(it, dict) and isinstance(it.get("text"), str): out.append(it["text"])
        elif isinstance(v, (dict, list)) and k.lower() not in ("pins", "sac", "special_ad_categories", "urls"):
          _walk(v)
  _walk(data)
  return "\n".join(out) if out else raw
def _parse_csp(raw_str):
  d = {}
  for pt in raw_str.split(";"):
    if t := pt.strip().split(): d[t[0].lower()] = " ".join(t[1:])
  return d


class _LP(HTMLParser):
  def __init__(self):
    super().__init__(convert_charrefs=True)
    self.h1s, self.h2s, self.ctas, self.vis, self.hid, self.comments, self.scripts, self.iframes, self.meta_csp, self.meta_refresh, self.events = ([] for _ in range(11))
    self._st, self._caps, self._buf, self._js, self._src = [], [], [], False, ""
  def handle_starttag(self, tag, attrs):
    t, ad = tag.lower(), {k.lower(): (v or "") for k, v in attrs}; sty = ad.get("style", "").lower().replace(" ", "")
    h = (self._st[-1][1] if self._st else False) or any(x in sty for x in ("display:none", "visibility:hidden")) or ad.get("aria-hidden", "").lower() == "true" or "hidden" in ad
    if t not in VOID: self._st.append((t, h))
    if t in ("h1", "h2", "button", "a"): self._caps.append([t, []])
    if t == "script": self._js, self._src, self._buf = True, ad.get("src", ""), []
    elif t == "iframe" and ad.get("src"): self.iframes.append(ad["src"])
    elif t == "meta" and (cnt := ad.get("content")):
      he = ad.get("http-equiv", "").lower()
      if he == "content-security-policy": self.meta_csp.append(cnt)
      elif he == "refresh":
        if m := re.search(r"(?i)\burl\s*=\s*['\"]?([^'\"\s;>]+)", cnt): self.meta_refresh.append(m.group(1).strip())
      self.hid.append(cnt)
    self.events.extend((t, v) for k, v in ad.items() if k.startswith("on") and v)
  def handle_endtag(self, tag):
    t = tag.lower()
    if t == "script" and self._js: self.scripts.append((self._src, "".join(self._buf))); self._js, self._src, self._buf = False, "", []
    for i in range(len(self._caps) - 1, -1, -1):
      if self._caps[i][0] == t:
        _, buf = self._caps.pop(i); txt = " ".join("".join(buf).split())
        if t == "h1" and txt: self.h1s.append(txt)
        elif t == "h2" and txt: self.h2s.append(txt)
        elif t in ("button", "a") and txt and len(txt) <= 60: self.ctas.append(txt)
        break
    for i in range(len(self._st) - 1, -1, -1):
      if self._st[i][0] == t: del self._st[i:]; break
  def handle_data(self, data):
    if self._js: self._buf.append(data); return
    top, h = self._st[-1] if self._st else ("", False)
    if top not in ("style", "script"):
      for _, buf in self._caps: buf.append(data)
      if data.strip(): (self.hid if h else self.vis).append(data.strip())
  def handle_comment(self, data): self.comments.append(data)
class _TraceRedir(ur.HTTPRedirectHandler):
  def __init__(self): super().__init__(); self.hops = []
  def redirect_request(self, req, fp, code, msg, headers, newurl):
    abs_url = up.urljoin(req.full_url, newurl); _safe_url(abs_url)
    self.hops.append({"code": code, "from": req.full_url, "to": abs_url}); return super().redirect_request(req, fp, code, msg, headers, abs_url)
def _audit_gtm(path, iss):
  if not Path(path).is_file(): return {"error": f"GTM file not found: {path}"}
  raw = Path(path).read_text("utf-8", errors="replace"); act, psd, lnk, con = [], [], False, False
  try:
    cv = json.loads(raw); cv = (cv.get("containerVersion") or cv) if isinstance(cv, dict) else {}
    if not isinstance(cv, dict): cv = {}
    con = any("consent" in str(tr.get("type", "")).lower() for tr in (cv.get("trigger") or []) if isinstance(tr, dict))
    tlist = cv.get("tag") or cv.get("tags") or (cv.get("resource", {}).get("tags") if isinstance(cv.get("resource"), dict) else None) or []
    for t in tlist:
      if not isinstance(t, dict): continue
      is_p = bool(t.get("paused") or t.get("__paused") or str(t.get("function", "")) == "__paused")
      tt, pm = str(t.get("type", t.get("function", ""))), {x.get("key"): x.get("value") for x in (t.get("parameter") or []) if isinstance(x, dict)}
      con |= bool(t.get("consentSettings")); (psd if is_p else act).append({"type": tt, "params": pm})
      if not is_p and (tt.lower() in ("gclidw", "__gclidw") or "conversion linker" in str(t.get("name", "")).lower()): lnk = True
  except json.JSONDecodeError:
    psd = [{} for _ in re.findall(r'"function"\s*:\s*"__paused"|__paused\s*:\s*(?:!0|true)', raw)]
    act = [{"type": m, "params": {}} for m in re.findall(r'"function"\s*:\s*"(__(?:awct|gaawc|gclidw|html))"', raw)]
    lnk, con = bool(re.search(r'"__gclidw"', raw)), bool(re.search(r"ad_storage|consent_init", raw))
  ks, gads = Counter(), False
  for t in act:
    pm = t["params"]
    if t["type"].lower() in ("awct", "__awct") or "conversionLabel" in pm:
      gads = True
      if (cid := f"{pm.get('conversionId','')}/{pm.get('conversionLabel','')}") != "/": ks[f"gads:{cid}"] += 1
    for pid in re.findall(r"fbq\(\s*['\"]init['\"]\s*,\s*['\"]([0-9]+)['\"]", str(pm.get("html", ""))): ks[f"meta:{pid}"] += 1
  for k, c in ks.items():
    if c > 1: _add(iss, "blocker", "GTM_DUPLICATE_CONVERSION_TAG", path, f"Active GTM '{k}' x{c}.")
  if gads and not lnk: _add(iss, "high", "GTM_MISSING_CONVERSION_LINKER", path, "Missing Conversion Linker (gclidw).")
  if psd: _add(iss, "info", "GTM_PAUSED_TAGS_EXCLUDED", path, f"{len(psd)} paused tag(s) excluded.")
  return {"gtm_file": path, "active_tag_count": len(act), "paused_tag_count": len(psd), "has_conversion_linker": lnk, "has_consent_config": con}
def scan_lp(target, gtm_path=None, ad_copy_path=None, no_network=False):
  iss, hops, hdr_csps, st, furl, html, ttfb_ms = [], [], [], None, target, "", None
  if target.startswith(("http://", "https://")):
    if no_network: return {"error": "--no-network with live URL."}
    try: _safe_url(target)
    except ValueError as e: return {"error": str(e)}
    p = up.urlsplit(target); q = up.parse_qsl(p.query, keep_blank_values=True)
    q.extend((k, v) for k, v in PROBE.items() if k not in {x.lower() for x, _ in q})
    sent = {k.lower(): v for k, v in q if k.lower() in PROBE}
    tr = _TraceRedir(); req = ur.Request(up.urlunsplit((p.scheme, p.netloc, p.path, up.urlencode(q), p.fragment)), headers={"User-Agent": "Mozilla/5.0 (compatible; ads-receipts/1.0)"})
    t0 = time.monotonic()
    try:
      with ur.build_opener(tr).open(req, timeout=15) as r:
        ttfb_ms = round((time.monotonic() - t0) * 1000, 1); st, furl = r.status, r.geturl()
        hdr_csps = r.headers.get_all("content-security-policy") or []
        html = r.read(MAX_BYTES).decode("utf-8", "replace")
    except ue.HTTPError as e:
      ttfb_ms = round((time.monotonic() - t0) * 1000, 1); st, furl = e.code, e.geturl()
      hdr_csps = e.headers.get_all("content-security-policy") or [] if e.headers else []
      html = e.read(MAX_BYTES).decode("utf-8", "replace"); _add(iss, "blocker", "LP_HTTP_ERROR", furl, f"HTTP {st}.")
    except Exception as e: return {"error": f"Fetch failed: {e}"}
    if p.scheme.lower() == "http" or up.urlsplit(furl).scheme.lower() == "http": _add(iss, "high", "LP_INSECURE_HTTP", furl, "Insecure HTTP (missing HTTPS/TLS).")
    hops = tr.hops; ql = {k.lower(): v for k, v in up.parse_qsl(up.urlsplit(furl).query, keep_blank_values=True)}
    if s := [k for k in sent if k not in ql]: _add(iss, "blocker", "CLICK_ID_STRIPPED_REDIRECT", furl, f"Stripped ({len(hops)} hops): {','.join(s)}.")
    if m := [f"{k}:{v}->{ql[k]}" for k, v in sent.items() if k in ql and ql[k] != v]: _add(iss, "blocker", "CLICK_ID_CASE_MUTATED", furl, f"Mutated: {','.join(m)}.")
  else:
    if not (fp := Path(target)).is_file(): return {"error": f"File not found: {target}"}
    html = fp.read_text("utf-8", errors="replace")
  pr = _LP(); pr.feed(html); js = "\n".join(s + "\n" + b for s, b in pr.scripts)
  for dst in pr.meta_refresh:
    if "?" not in dst and not dst.startswith("#"): _add(iss, "blocker", "CLICK_ID_STRIPPED_REDIRECT", target, f"HTML meta-refresh to '{dst}' drops query.")
  for m in JRED.finditer(html):
    if "location.search" not in html and "?" not in (dst := m.group(1).strip()) and not dst.startswith("#"): _add(iss, "blocker", "CLICK_ID_STRIPPED_REDIRECT", target, f"HTML js-location to '{dst}' drops query.")
  tags = {k: bool(re.search(pat, html)) for k, pat in TAG_PATS.items()} | {"gtm": sorted(set(re.findall(r"GTM-[A-Z0-9]+", html)))}
  is_shop = bool(re.search(r"Shopify\.shop|cdn\.shopify\.com|web-pixels-manager|shopify-checkout", html, re.I))
  if is_shop:
    if re.search(r"additional_scripts|ScriptTag|checkout\.liquid", html, re.I): _add(iss, "high", "SHOPIFY_LEGACY_SCRIPT_DEPRECATED", target, "Legacy Shopify checkout/ScriptTag.")
    if not tags["meta_pixel"] and not tags["gtag"]: _add(iss, "info", "SHOPIFY_WEB_PIXELS_SANDBOX", target, "Shopify Web Pixels run outside theme HTML.")
  if re.search(r"fbq\.loaded\s*=\s*(?:true|!0)", js) and not re.search(r"fbevents\.js", html): _add(iss, "high", "FBQ_STUB_NO_FBEVENTS", target, "Inline fbq.loaded stub without fbevents.js.")
  for pid, c in Counter(re.findall(r"fbq\(\s*['\"]init['\"]\s*,\s*['\"]([0-9]{6,})['\"]", js)).items():
    if c > 1: _add(iss, "blocker", "DUPLICATE_META_PIXEL_INIT", target, f"Meta Pixel {pid} init x{c}.")
  for gid, c in Counter(re.findall(r"gtag\(\s*['\"]config['\"]\s*,\s*['\"]((?:G|AW)-[A-Z0-9-]+)['\"]", js)).items():
    if c > 1: _add(iss, "high", "DUPLICATE_GTAG_CONFIG", target, f"Google tag {gid} x{c}.")
  con = {k: bool(re.search(rf"['\"]?{k}['\"]?\s*:", html)) for k in CONSENT_K}
  if any(con.values()) and not all(con.values()): _add(iss, "high", "CONSENT_MODE_V2_INCOMPLETE", target, f"Missing: {','.join(k for k, v in con.items() if not v)}.")
  clk = re.compile(r"(?i)(?:fbq\s*\(\s*['\"]track['\"]\s*,\s*['\"](?:Lead|Purchase|CompleteRegistration)['\"]|gtag\s*\(\s*['\"]event['\"]\s*,\s*['\"](?:generate_lead|purchase|conversion)['\"])")
  if any(clk.search(ev) for _, ev in pr.events) or re.search(r"(?is)addEventListener\s*\(\s*['\"]click['\"][\s\S]{0,200}(?:fbq\s*\(\s*['\"]track['\"]\s*,\s*['\"](?:Lead|Purchase)|gtag\s*\(\s*['\"]event['\"]\s*,\s*['\"](?:generate_lead|conversion))", js): _add(iss, "high", "FORM_CLICK_CONVERSION_ANTIPATTERN", target, "Conversion fires on click.")
  if wh := sorted({w for src in pr.iframes for w in ("calendly.com", "typeform.com", "hsforms", "stripe.com", "acuityscheduling.com") if w in src.lower()}): _add(iss, "info", "THIRD_PARTY_IFRAME_WIDGET", target, f"Iframe(s): {','.join(wh)}.")
  csp_pols = [p_d for rc in pr.meta_csp + hdr_csps if (p_d := _parse_csp(rc))]
  csp = {k: v for p_d in csp_pols for k, v in p_d.items()}
  if tags["meta_pixel"] and csp_pols:
    seen_csp = set()
    for pol in csp_pols:
      if (fa := pol.get("form-action", "")) and "facebook.com" not in fa and "*" not in fa and "CSP_FORM_ACTION_BLOCKS_META" not in seen_csp:
        seen_csp.add("CSP_FORM_ACTION_BLOCKS_META"); _add(iss, "blocker", "CSP_FORM_ACTION_BLOCKS_META", target, f"CSP form-action ('{fa}') drops Meta POSTs.")
      for dk, host in (("script-src", "connect.facebook.net"), ("connect-src", "facebook.com"), ("img-src", "facebook.com")):
        cd = f"CSP_{dk.upper().replace('-', '_')}_BLOCKS_META"
        if (v := pol.get(dk) or pol.get("default-src", "")) and host not in v and "*" not in v and "https:" not in v and cd not in seen_csp:
          seen_csp.add(cd); _add(iss, "high", cd, target, f"CSP {dk} blocks {host}.")
  for b in pr.comments + pr.hid:
    if PINJ.search(b): _add(iss, "blocker", "PROMPT_INJECTION", target, b.strip()[:60]); break
  if STL.search(html): _add(iss, "medium", "STEALTH_UNICODE_IN_HTML", target, "Stealth Unicode.")
  prices = sorted(set(PRC.findall(" ".join(pr.vis))))[:10]
  scent = {"h1": pr.h1s[:3], "subheads": pr.h2s[:5], "ctas": list(dict.fromkeys(pr.ctas))[:10], "prices": prices}
  if ad_copy_path and Path(ad_copy_path).is_file():
    at = _extract_copy_text(ad_copy_path); ap = set(PRC.findall(at))
    ap_n, lp_n = {x for x in (_norm_price(p_s) for p_s in ap) if x}, {x for x in (_norm_price(p_s) for p_s in prices) if x}
    if ap_n and lp_n and not (ap_n & lp_n): _add(iss, "high", "SCENT_TRAIL_PRICE_MISMATCH", target, f"Ad prices {sorted(ap)} not on LP.")
    aw = {w for w in re.findall(r"[a-z]{4,}", at.lower()) if w not in ("with", "your", "from", "that", "this", "more", "free")}
    hw = set(re.findall(r"[a-z]{4,}", " ".join(pr.h1s + pr.h2s).lower())); scent["ad_copy_keyword_overlap"] = sorted(aw & hw)[:15]
    if aw and not (aw & hw): _add(iss, "medium", "SCENT_TRAIL_HEADLINE_MISMATCH", target, "Zero H1/H2 overlap.")
  kb = round(len(html.encode()) / 1024.0, 2)
  if kb > 600: _add(iss, "medium", "LARGE_HTML_PAYLOAD", target, f"HTML {kb} KB (>600).")
  return {"target": target, "final_url": furl, "http_status": st, "ttfb_ms": ttfb_ms, "redirect_hops": hops, "html_payload_kb": kb, "is_shopify": is_shop, "tags_detected": tags, "consent_mode_v2": con, "csp_directives": csp, "gtm": _audit_gtm(gtm_path, iss) if gtm_path else None, "scent_trail": scent, "issues": iss, "summary": {"total_issues": len(iss), "blockers": sum(i["severity"] == "blocker" for i in iss), "high": sum(i["severity"] == "high" for i in iss)}, "gaps": ["rendered_dom", "sendBeacon_runtime", "production_csp_runtime", "crux_field_lcp_inp", "fbq_callMethod_runtime"]}
