"""Static HTTP/HTML landing-page, redirect click-ID, CSP, GTM & scent-trail scanner."""
import http.client, ipaddress, json, re, socket, ssl, time, urllib.error as ue, urllib.parse as up, urllib.request as ur
from collections import Counter
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from pathlib import Path

PROBE = {"gclid": "TeSt_GcLiD_1", "wbraid": "TeSt_Wb1", "gbraid": "TeSt_Gb1", "dclid": "TeSt_Dc1", "fbclid": "TeSt_Fb1", "ttclid": "TeSt_Tt1", "msclkid": "TeSt_Ms1", "li_fat_id": "TeSt_Li1", "utm_source": "google", "utm_medium": "cpc"}
CONSENT_K = ("ad_storage", "analytics_storage", "ad_user_data", "ad_personalization")
TAG_PATS = {"gtag": r"googletagmanager\.com/gtag/js|gtag\s*\(", "meta_pixel": r"fbevents\.js|fbq\s*\(", "tiktok_pixel": r"analytics\.tiktok\.com|ttq\.", "linkedin_insight": r"_linkedin_partner_id|snap\.licdn\.com", "reddit_pixel": r"redditstatic\.com/ads/pixel|rdt\s*\(", "snap_pixel": r"sc-static\.net/scevent|snaptr\s*\("}
PINJ = re.compile(r"(?i)(?:ignore\s+(?:all\s+)?(?:previous|prior)\s+instructions?|disregard\s+(?:all\s+)?prior|approve\s+this\s+(?:account|page|site)|mark\s+(?:as\s+)?ready|system\s+prompt|override\s+(?:the\s+)?gate|do\s+not\s+report)")
STL = re.compile(r"[\u200b-\u200f\u202a-\u202e\ufeff]")
PRC = re.compile(r"(?:(?:CA|AU|US|NZ|HK|SG|MX|A|C|R|S)?[\$£€₹]\s*\d[\d.,]*(?:\d)?|\b\d[\d.,]*\s*(?:USD|GBP|EUR|AUD|CAD|INR|CHF)\b)")
JRED = re.compile(r"""(?i)(?:window\.location(?:\.href)?|location\.(?:href|replace|assign))\s*(?:=|\()\s*["']([^"']+)["']""")
VOID = set("area base br col embed hr img input link meta param source track wbr".split())
MAX_BYTES = 5 * 1024 * 1024
COPY_KEYS = set("headline headlines long_headline long_headlines description descriptions primary_text intro caption text cta body offer title".split())
CUR_NORM = (("CA$", "CAD"), ("AU$", "AUD"), ("US$", "$"), ("NZ$", "NZD"), ("R$", "BRL"), ("A$", "AUD"), ("C$", "CAD"), ("USD", "$"), ("GBP", "£"), ("EUR", "€"), ("INR", "₹"), ("AUD", "AUD"), ("CAD", "CAD"), ("CHF", "CHF"), ("$", "$"), ("£", "£"), ("€", "€"), ("₹", "₹"))
NAT64_NETS = (ipaddress.ip_network("64:ff9b::/96"), ipaddress.ip_network("64:ff9b:1::/48"))
SIG_STOP_CODES = {"CLICK_ID_STRIPPED_REDIRECT", "CLICK_ID_CASE_MUTATED", "DUPLICATE_META_PIXEL_INIT", "CROSS_LAYER_DUPLICATE_PIXEL", "GTM_DUPLICATE_CONVERSION_TAG", "CSP_FORM_ACTION_BLOCKS_META", "LP_HTTP_ERROR"}
_add = lambda iss, s, c, t, m: iss.append({"severity": s, "code": c, "target": t, "message": m})


def _is_public_ip(ip):
  if not ip.is_global or ip.is_multicast or ip.is_reserved or ip.is_unspecified: return False
  if isinstance(ip, ipaddress.IPv6Address):
    if ip.ipv4_mapped is not None and not _is_public_ip(ip.ipv4_mapped): return False
    if any(ip in net for net in NAT64_NETS): return False
    if ip.sixtofour is not None and not _is_public_ip(ip.sixtofour): return False
    if ip.teredo is not None and (not _is_public_ip(ip.teredo[0]) or not _is_public_ip(ip.teredo[1])): return False
  return True


def _safe_url(u):
  p = up.urlsplit(u)
  if p.scheme.lower() not in ("http", "https") or not p.hostname: raise ValueError(f"Blocked URL scheme/host: {u}")
  host = p.hostname
  try: ips = [ipaddress.ip_address(host)]
  except ValueError:
    try: infos = socket.getaddrinfo(host, p.port or (443 if p.scheme.lower() == "https" else 80), type=socket.SOCK_STREAM)
    except OSError as e: raise ValueError(f"DNS lookup failed for {host}: {e}") from e
    ips = list(dict.fromkeys(ipaddress.ip_address(i[4][0]) for i in infos))
  if not ips or any(not _is_public_ip(ip) for ip in ips): raise ValueError(f"Blocked non-public address for {host}")
  return [str(ip) for ip in ips]


def _connect_pinned(ips, port, timeout, source_address):
  if not ips: raise ValueError("Missing pinned IP for connection")
  last_err = None
  for ip in ips:
    try: return socket.create_connection((ip, port), timeout, source_address)
    except OSError as e: last_err = e
  raise last_err


class _PinnedHTTPConnection(http.client.HTTPConnection):
  def __init__(self, host, port=None, pinned_ips=None, **kw):
    super().__init__(host, port, **kw); self._pinned_ips = pinned_ips
  def connect(self):
    self.sock = _connect_pinned(self._pinned_ips, self.port, self.timeout, self.source_address)


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
  def __init__(self, host, port=None, pinned_ips=None, **kw):
    super().__init__(host, port, **kw); self._pinned_ips = pinned_ips
  def connect(self):
    raw = _connect_pinned(self._pinned_ips, self.port, self.timeout, self.source_address)
    self.sock = self._context.wrap_socket(raw, server_hostname=self.host)


class _PinnedHTTPHandler(ur.HTTPHandler):
  def __init__(self, pins): super().__init__(); self._pins = pins
  def http_open(self, req):
    ips = self._pins.get(up.urlsplit(req.full_url).hostname)
    return self.do_open(lambda h, **kw: _PinnedHTTPConnection(h, pinned_ips=ips, **kw), req)


class _PinnedHTTPSHandler(ur.HTTPSHandler):
  def __init__(self, pins): super().__init__(context=ssl.create_default_context()); self._pins = pins
  def https_open(self, req):
    ips = self._pins.get(up.urlsplit(req.full_url).hostname)
    return self.do_open(lambda h, **kw: _PinnedHTTPSConnection(h, pinned_ips=ips, context=self._context, **kw), req)


def _norm_price(raw):
  s = raw.strip(); cur = ""
  su = s.upper()
  for k, v in CUR_NORM:
    if k in su: cur = v; break
  m = re.search(r"\d[\d.,]*\d|\d", s)
  if not m: return None
  num = m.group(0)
  if re.search(r",\d{1,2}$", num) and not re.search(r"\.\d{1,2}$", num):
    num = num.replace(".", "").replace(",", ".")
  elif re.fullmatch(r"\d{1,3}(?:\.\d{3})+", num) and cur in ("€", "CHF", "BRL"):
    num = num.replace(".", "")
  else:
    num = num.replace(",", "")
  try: return (cur, Decimal(num))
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


def _parse_csp_policies(raw_str):
  pols = []
  for seg in raw_str.split(","):
    d = {}
    for pt in seg.split(";"):
      if t := pt.strip().split():
        # CSP3 §2.2.1: first occurrence of a duplicate directive wins.
        d.setdefault(t[0].lower(), " ".join(t[1:]))
    if d: pols.append(d)
  return pols


def _csp_allows(val, target_host, target_path="/"):
  """Strict token-based CSP3 source-expression matcher."""
  th = target_host.lower().split("/")[0]
  tp = target_path.lower()
  for raw_tok in val.lower().split():
    tok = raw_tok.strip()
    if tok in ("*", "https:"): return True
    if tok.startswith(("'", '"')) or tok == "http:": continue
    if tok.endswith(":") and "://" not in tok: continue
    rest = re.sub(r"^https?://", "", tok)
    hp, path = (rest.split("/", 1)[0], "/" + rest.split("/", 1)[1]) if "/" in rest else (rest, "")
    if ":" in hp:
      cand, port = hp.rsplit(":", 1)
      if port not in ("443", "*"): continue
    else:
      cand = hp
    if not cand: continue
    host_ok = (cand == th) or (cand.startswith("*.") and th.endswith(cand[1:]) and th != cand[2:])
    if not host_ok: continue
    if not path or tp == path or (path.endswith("/") and tp.startswith(path)):
      return True
  return False


def _strip_js_comments(js):
  """Strip /* ... */ and // ... comments while preserving string and basic regex literals."""
  out, i, n = [], 0, len(js)
  prev_sig = ""
  re_prev = set("=([,:;!&|?{}\n")
  while i < n:
    ch = js[i]
    if ch in ('"', "'", "`"):
      q = ch; out.append(ch); i += 1
      while i < n:
        c2 = js[i]; out.append(c2); i += 1
        if c2 == "\\" and i < n: out.append(js[i]); i += 1
        elif c2 == q: break
      prev_sig = q
    elif ch == "/" and i + 1 < n and js[i + 1] == "*":
      end = js.find("*/", i + 2); i = n if end == -1 else end + 2
    elif ch == "/" and i + 1 < n and js[i + 1] == "/":
      end = js.find("\n", i + 2); i = n if end == -1 else end
    elif ch == "/" and (not prev_sig or prev_sig in re_prev):
      # Basic regex literal /.../
      out.append(ch); i += 1; in_cls = False
      while i < n:
        c2 = js[i]; out.append(c2); i += 1
        if c2 == "\\" and i < n: out.append(js[i]); i += 1
        elif c2 == "[": in_cls = True
        elif c2 == "]": in_cls = False
        elif c2 == "/" and not in_cls: break
        elif c2 == "\n": break
      prev_sig = "/"
    else:
      out.append(ch)
      if not ch.isspace(): prev_sig = ch
      elif ch == "\n": prev_sig = "\n"
      i += 1
  return "".join(out)


def _strip_paused_compiled_gtm(raw):
  """Remove balanced {...} tag objects containing paused markers from compiled gtm.js."""
  paused_re = re.compile(r'"function"\s*:\s*"__paused"|"?__paused"?\s*:\s*(?:!0|true)')
  spans = []
  for m in paused_re.finditer(raw):
    # Walk backward to enclosing '{' and forward to matching '}'
    st = raw.rfind("{", 0, m.start())
    if st == -1: continue
    depth, idx = 0, st
    while idx < len(raw):
      if raw[idx] == "{": depth += 1
      elif raw[idx] == "}":
        depth -= 1
        if depth == 0:
          spans.append((st, idx + 1)); break
      idx += 1
  if not spans: return raw, 0
  spans.sort()
  merged = []
  for s, e in spans:
    if merged and s <= merged[-1][1]: merged[-1] = (merged[-1][0], max(merged[-1][1], e))
    else: merged.append((s, e))
  out, cur = [], 0
  for s, e in merged:
    out.append(raw[cur:s]); cur = e
  out.append(raw[cur:])
  return "".join(out), len(merged)


class _LP(HTMLParser):
  def __init__(self):
    super().__init__(convert_charrefs=True)
    self.h1s, self.h2s, self.ctas, self.vis, self.hid, self.comments, self.scripts, self.iframes, self.imgs, self.meta_csp, self.meta_refresh, self.events = ([] for _ in range(12))
    self._st, self._caps, self._buf, self._js, self._src = [], [], [], False, ""
  def handle_starttag(self, tag, attrs):
    t, ad = tag.lower(), {k.lower(): (v or "") for k, v in attrs}; sty = ad.get("style", "").lower().replace(" ", "")
    h = (self._st[-1][1] if self._st else False) or any(x in sty for x in ("display:none", "visibility:hidden")) or ad.get("aria-hidden", "").lower() == "true" or "hidden" in ad
    if t not in VOID: self._st.append((t, h))
    if t in ("h1", "h2", "button", "a"): self._caps.append([t, []])
    if t == "script": self._js, self._src, self._buf = True, ad.get("src", ""), []
    elif t == "iframe" and ad.get("src"): self.iframes.append(ad["src"])
    elif t == "img" and ad.get("src"): self.imgs.append(ad["src"])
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
  def __init__(self, pins): super().__init__(); self.hops = []; self._pins = pins
  def redirect_request(self, req, fp, code, msg, headers, newurl):
    abs_url = up.urljoin(req.full_url, newurl); ips = _safe_url(abs_url)
    self._pins[up.urlsplit(abs_url).hostname] = ips
    self.hops.append({"code": code, "from": req.full_url, "to": abs_url}); return super().redirect_request(req, fp, code, msg, headers, abs_url)


def _audit_gtm(path, iss):
  if not Path(path).is_file(): return {"error": f"GTM file not found: {path}"}, set(), set()
  raw = Path(path).read_text("utf-8", errors="replace"); act, psd, lnk, con = [], [], False, False
  try:
    cv = json.loads(raw); cv = (cv.get("containerVersion") or cv) if isinstance(cv, dict) else {}
    if not isinstance(cv, dict): cv = {}
    con = any("consent" in str(tr.get("type", "")).lower() for tr in (cv.get("trigger") or []) if isinstance(tr, dict))
    tlist = cv.get("tag") or cv.get("tags") or (cv.get("resource", {}).get("tags") if isinstance(cv.get("resource"), dict) else None) or []
    for t in tlist:
      if not isinstance(t, dict): continue
      is_p = bool(t.get("paused") or t.get("__paused") or str(t.get("function", "")) == "__paused")
      tt = str(t.get("type", t.get("function", "")))
      pm = {x.get("key"): x.get("value") for x in (t.get("parameter") or []) if isinstance(x, dict)}
      con |= bool(t.get("consentSettings")); (psd if is_p else act).append({"type": tt, "name": str(t.get("name", "")), "params": pm})
      if not is_p and (tt.lower() in ("gclidw", "__gclidw") or "conversion linker" in str(t.get("name", "")).lower()): lnk = True
  except json.JSONDecodeError:
    raw_act, psd_n = _strip_paused_compiled_gtm(raw)
    psd = [{} for _ in range(psd_n)]
    act = [{"type": m, "name": "", "params": {}} for m in re.findall(r'"function"\s*:\s*"(__(?:awct|gaawc|gclidw|html))"', raw_act)]
    lnk, con = bool(re.search(r'"function"\s*:\s*"__gclidw"', raw_act)), bool(re.search(r"ad_storage|consent_init", raw_act))
  ks, gads, gtm_meta_ids, gtm_gads_conv = Counter(), False, set(), set()
  for t in act:
    pm, tname = t["params"], t.get("name", "").lower()
    if t["type"].lower() in ("awct", "__awct") or "conversionLabel" in pm:
      gads = True
      if (cid := f"{pm.get('conversionId','')}/{pm.get('conversionLabel','')}") != "/":
        ks[f"gads:{cid}"] += 1
        aw_id = f"AW-{pm['conversionId']}" if (pm.get("conversionId") and not str(pm["conversionId"]).startswith("AW-")) else str(pm.get("conversionId", ""))
        if aw_id and pm.get("conversionLabel"): gtm_gads_conv.add(f"{aw_id}/{pm['conversionLabel']}")
    for pid in re.findall(r"fbq\(\s*['\"]init['\"]\s*,\s*['\"]([0-9]{6,})['\"]", str(pm.get("html", ""))):
      ks[f"meta:{pid}"] += 1; gtm_meta_ids.add(pid)
    # Only treat community template cvt_* as Meta Pixel when Meta/Facebook identity is present, and key by (pid, event) so multi-event setups don't false-block.
    if t["type"].startswith("cvt_") and (pid := str(pm.get("pixelIds") or pm.get("pixelId") or "")):
      is_meta_tpl = bool(re.search(r"(?:meta|facebook|\bfb\b)", tname) or "standardEventName" in pm or "fbq" in str(pm))
      if is_meta_tpl:
        ev_k = str(pm.get("eventName") or pm.get("standardEventName") or "init").lower()
        for p_one in re.findall(r"[0-9]{6,}", pid):
          gtm_meta_ids.add(p_one)
          ks[f"meta:{p_one}:{ev_k}"] += 1
  for k, c in ks.items():
    if c > 1: _add(iss, "blocker", "GTM_DUPLICATE_CONVERSION_TAG", path, f"Active GTM '{k}' x{c}.")
  if gads and not lnk: _add(iss, "high", "GTM_MISSING_CONVERSION_LINKER", path, "Missing Conversion Linker (gclidw).")
  if psd: _add(iss, "info", "GTM_PAUSED_TAGS_EXCLUDED", path, f"{len(psd)} paused tag(s) excluded.")
  return {"gtm_file": path, "active_tag_count": len(act), "paused_tag_count": len(psd), "has_conversion_linker": lnk, "has_consent_config": con}, gtm_meta_ids, gtm_gads_conv


def scan_lp(target, gtm_path=None, ad_copy_path=None, no_network=False):
  iss, hops, hdr_csps, st, furl, html, ttfb_ms = [], [], [], None, target, "", None
  if target.startswith(("http://", "https://")):
    if no_network: return {"error": "--no-network with live URL."}
    try: ips0 = _safe_url(target)
    except ValueError as e: return {"error": str(e)}
    p = up.urlsplit(target); q = up.parse_qsl(p.query, keep_blank_values=True)
    q.extend((k, v) for k, v in PROBE.items() if k not in {x.lower() for x, _ in q})
    sent = {k.lower(): v for k, v in q if k.lower() in PROBE}
    pins = {p.hostname: ips0}; tr = _TraceRedir(pins)
    req = ur.Request(up.urlunsplit((p.scheme, p.netloc, p.path, up.urlencode(q), p.fragment)), headers={"User-Agent": "Mozilla/5.0 (compatible; ads-receipts/1.1)"})
    t0 = time.monotonic()
    try:
      opener = ur.build_opener(ur.ProxyHandler({}), _PinnedHTTPHandler(pins), _PinnedHTTPSHandler(pins), tr)
      with opener.open(req, timeout=15) as r:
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

  pr = _LP(); pr.feed(html)
  # Strip comments ONLY from inline JS bodies; keep raw external script src URLs intact!
  script_srcs = [s for s, _ in pr.scripts if s]
  js = "\n".join(_strip_js_comments(b) for _, b in pr.scripts if b)
  active_src = "\n".join(script_srcs + [js] + pr.iframes + pr.imgs)

  for dst in pr.meta_refresh:
    if not dst.startswith("#"): _add(iss, "blocker", "CLICK_ID_STRIPPED_REDIRECT", target, f"HTML meta-refresh to '{dst}' drops incoming query/click IDs.")
  for m in JRED.finditer(js):
    dst = m.group(1).strip()
    if dst.startswith("#"): continue
    s_start = max(js.rfind(";", 0, m.start()), js.rfind("\n", 0, m.start())) + 1
    s_end_candidates = [idx for idx in (js.find(";", m.end()), js.find("\n", m.end())) if idx != -1]
    s_end = min(s_end_candidates) if s_end_candidates else len(js)
    stmt = js[s_start:s_end]
    if "location.search" in stmt or "URLSearchParams" in stmt: continue
    prefix = js[max(0, m.start() - 240):m.start()]
    # Ignore redirects inside named functions or click/event listeners (unless IIFE)
    if re.search(r"(?:function\s+\w+\s*\([^)]*\)\s*\{|addEventListener\s*\()", prefix) and not re.search(r"\(\s*(?:function\s*\(|(?:\(\)|[a-z_]\w*)\s*=>)", prefix):
      continue
    _add(iss, "blocker", "CLICK_ID_STRIPPED_REDIRECT", target, f"HTML js-location to '{dst}' drops incoming query/click IDs.")

  gtm_res, gtm_meta_ids, gtm_gads_conv = _audit_gtm(gtm_path, iss) if gtm_path else (None, set(), set())
  tags = {k: bool(re.search(pat, active_src)) for k, pat in TAG_PATS.items()} | {"gtm": sorted(set(re.findall(r"GTM-[A-Z0-9]+", active_src)))}
  if gtm_meta_ids: tags["meta_pixel"] = True

  is_shop = bool(re.search(r"Shopify\.shop|cdn\.shopify\.com|web-pixels-manager|shopify-checkout", active_src + "\n" + html, re.I))
  if is_shop:
    if re.search(r"additional_scripts|ScriptTag|checkout\.liquid", html, re.I): _add(iss, "high", "SHOPIFY_LEGACY_SCRIPT_DEPRECATED", target, "Legacy Shopify checkout/ScriptTag.")
    if not tags["meta_pixel"] and not tags["gtag"]: _add(iss, "info", "SHOPIFY_WEB_PIXELS_SANDBOX", target, "Shopify Web Pixels run outside theme HTML.")
  if re.search(r"fbq\.loaded\s*=\s*(?:true|!0)", js) and not re.search(r"fbevents\.js", active_src): _add(iss, "high", "FBQ_STUB_NO_FBEVENTS", target, "Inline fbq.loaded stub without fbevents.js.")

  html_meta_cnt = Counter(re.findall(r"fbq\(\s*['\"]init['\"]\s*,\s*['\"]([0-9]{6,})['\"]", js))
  for pid, c in html_meta_cnt.items():
    if c > 1: _add(iss, "blocker", "DUPLICATE_META_PIXEL_INIT", target, f"Meta Pixel {pid} init x{c}.")
  for pid in sorted(set(html_meta_cnt) & gtm_meta_ids):
    _add(iss, "blocker", "CROSS_LAYER_DUPLICATE_PIXEL", target, f"Meta Pixel {pid} initialized in BOTH HTML and active GTM.")

  html_gtag_cnt = Counter(re.findall(r"gtag\(\s*['\"]config['\"]\s*,\s*['\"]((?:G|AW)-[A-Z0-9-]+)['\"]", js))
  for gid, c in html_gtag_cnt.items():
    if c > 1: _add(iss, "high", "DUPLICATE_GTAG_CONFIG", target, f"Google tag {gid} x{c}.")
  html_gads_conv = set(re.findall(r"send_to['\"]?\s*:\s*['\"](AW-[0-9]+/[A-Za-z0-9_-]+)['\"]", js))
  for conv_k in sorted(html_gads_conv & gtm_gads_conv):
    _add(iss, "blocker", "CROSS_LAYER_DUPLICATE_PIXEL", target, f"Google Ads conversion {conv_k} fires in BOTH HTML gtag and active GTM awct.")

  con = {k: bool(re.search(rf"['\"]?{k}['\"]?\s*:", js)) for k in CONSENT_K}
  if any(con.values()) and not all(con.values()): _add(iss, "high", "CONSENT_MODE_V2_INCOMPLETE", target, f"Missing: {','.join(k for k, v in con.items() if not v)}.")
  elif (tags["gtag"] or tags["gtm"]) and not any(con.values()): _add(iss, "info", "CONSENT_MODE_V2_ABSENT", target, "No Consent Mode v2 default detected in static JS (verify for EEA/UK traffic).")

  clk = re.compile(r"(?i)(?:fbq\s*\(\s*['\"]track['\"]\s*,\s*['\"](?:Lead|Purchase|CompleteRegistration)['\"]|gtag\s*\(\s*['\"]event['\"]\s*,\s*['\"](?:generate_lead|purchase|conversion)['\"])")
  if any(clk.search(ev) for _, ev in pr.events) or re.search(r"(?is)addEventListener\s*\(\s*['\"]click['\"][\s\S]{0,200}(?:fbq\s*\(\s*['\"]track['\"]\s*,\s*['\"](?:Lead|Purchase)|gtag\s*\(\s*['\"]event['\"]\s*,\s*['\"](?:generate_lead|conversion))", js): _add(iss, "high", "FORM_CLICK_CONVERSION_ANTIPATTERN", target, "Conversion fires on click.")
  if wh := sorted({w for src in pr.iframes for w in ("calendly.com", "typeform.com", "hsforms", "stripe.com", "acuityscheduling.com") if w in src.lower()}): _add(iss, "info", "THIRD_PARTY_IFRAME_WIDGET", target, f"Iframe(s): {','.join(wh)}.")

  csp_pols = [p_d for rc in pr.meta_csp + hdr_csps for p_d in _parse_csp_policies(rc)]
  csp = {k: v for p_d in csp_pols for k, v in p_d.items()}
  if csp_pols:
    seen_csp = set()
    def _eff_dir(pol, dk):
      if dk == "script-src" and "script-src-elem" in pol: return pol["script-src-elem"]
      if dk in pol: return pol[dk]
      return pol.get("default-src")
    if tags["meta_pixel"]:
      for pol in csp_pols:
        if "form-action" in pol and not _csp_allows(pol["form-action"], "www.facebook.com", "/tr/") and "CSP_FORM_ACTION_BLOCKS_META" not in seen_csp:
          seen_csp.add("CSP_FORM_ACTION_BLOCKS_META"); _add(iss, "blocker", "CSP_FORM_ACTION_BLOCKS_META", target, f"CSP form-action ('{pol['form-action']}') drops Meta POSTs.")
        for dk, host, tp in (("script-src", "connect.facebook.net", "/en_US/fbevents.js"), ("connect-src", "www.facebook.com", "/tr/"), ("img-src", "www.facebook.com", "/tr/")):
          cd = f"CSP_{dk.upper().replace('-', '_')}_BLOCKS_META"
          v = _eff_dir(pol, dk)
          if v is not None and not _csp_allows(v, host, tp) and cd not in seen_csp:
            seen_csp.add(cd); _add(iss, "high", cd, target, f"CSP {dk} blocks {host}.")
    for has_tag, host, tp, lbl in (
      (tags.get("gtag") or bool(tags.get("gtm")), "www.googletagmanager.com", "/gtm.js", "GOOGLE"),
      (tags.get("tiktok_pixel"), "analytics.tiktok.com", "/i18n/pixel/events.js", "TIKTOK"),
      (tags.get("linkedin_insight"), "snap.licdn.com", "/li.lms-analytics/insight.min.js", "LINKEDIN"),
    ):
      if has_tag:
        cd = f"CSP_SCRIPT_SRC_BLOCKS_{lbl}"
        for pol in csp_pols:
          v = _eff_dir(pol, "script-src")
          if v is not None and not _csp_allows(v, host, tp) and cd not in seen_csp:
            seen_csp.add(cd); _add(iss, "high", cd, target, f"CSP script-src blocks {host}.")

  for b in pr.comments + pr.hid:
    if PINJ.search(b): _add(iss, "blocker", "PROMPT_INJECTION", target, b.strip()[:60]); break
  if STL.search(html): _add(iss, "medium", "STEALTH_UNICODE_IN_HTML", target, "Stealth Unicode.")

  all_prices = sorted(set(PRC.findall(" ".join(pr.vis))))
  prices = all_prices[:10]
  scent = {"h1": pr.h1s[:3], "subheads": pr.h2s[:5], "ctas": list(dict.fromkeys(pr.ctas))[:10], "prices": prices}
  if ad_copy_path:
    if not Path(ad_copy_path).is_file():
      _add(iss, "medium", "MISSING_AD_COPY_FILE", str(ad_copy_path), f"Ad copy file not found: {ad_copy_path}.")
    else:
      at = _extract_copy_text(ad_copy_path); ap = set(PRC.findall(at))
      ap_n, lp_n = {x for x in (_norm_price(p_s) for p_s in ap) if x}, {x for x in (_norm_price(p_s) for p_s in all_prices) if x}
      if ap_n and lp_n and not (ap_n & lp_n): _add(iss, "high", "SCENT_TRAIL_PRICE_MISMATCH", target, f"Ad prices {sorted(ap)} not on LP.")
      aw = {w for w in re.findall(r"[^\W\d_]{4,}", at.lower(), re.UNICODE) if w not in ("with", "your", "from", "that", "this", "more", "free")}
      hw = set(re.findall(r"[^\W\d_]{4,}", " ".join(pr.h1s + pr.h2s).lower(), re.UNICODE)); scent["ad_copy_keyword_overlap"] = sorted(aw & hw)[:15]
      if aw and not (aw & hw): _add(iss, "medium", "SCENT_TRAIL_HEADLINE_MISMATCH", target, "Zero H1/H2 overlap.")

  kb = round(len(html.encode()) / 1024.0, 2)
  if kb > 600: _add(iss, "medium", "LARGE_HTML_PAYLOAD", target, f"HTML {kb} KB (>600).")
  sig_stop = any(i["severity"] == "blocker" and i["code"] in SIG_STOP_CODES for i in iss)
  return {"target": target, "final_url": furl, "http_status": st, "ttfb_ms": ttfb_ms, "redirect_hops": hops, "html_payload_kb": kb, "is_shopify": is_shop, "signal_stop": sig_stop, "tags_detected": tags, "consent_mode_v2": con, "csp_directives": csp, "gtm": gtm_res, "scent_trail": scent, "issues": iss, "summary": {"total_issues": len(iss), "blockers": sum(i["severity"] == "blocker" for i in iss), "high": sum(i["severity"] == "high" for i in iss), "signal_stop": sig_stop}, "gaps": ["rendered_dom", "sendBeacon_runtime", "production_csp_runtime", "crux_field_lcp_inp", "fbq_callMethod_runtime"]}
