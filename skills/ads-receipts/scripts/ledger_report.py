"""Receipt ledger validator, Spend Readiness Gate enforcer, REPORT.md renderer & JSON diff."""
import json, re
from collections import Counter
from pathlib import Path

MODES = set("audit tracking plan creative diagnose experiment".split())
MODELS = set("ecom-dtc b2b-saas local-service mobile-app ecom b2b local mobile mixed".split())
GATES = set("ready blocked insufficient_evidence".split())
PROVS = set("CSV HTML GTM SCRIPT API GA4 CRM HTTP LEGAL INFERRED".split())
C = re.compile
FIND_PIPE_RE = C(r"^FINDING:\s*([A-Z0-9_-]+)\s*\|\s*(blocker|high|medium|low|info)\s*\|\s*([^|]+?)\s*\|\s*(.+)$", re.I)
FIND_SPC_RE = C(r"^FINDING\s+([A-Z0-9_-]+)\s+(blocker|high|medium|low|info)\s+(CSV|HTML|GTM|SCRIPT|API|GA4|CRM|HTTP|LEGAL|INFERRED)\s+([^\s]+)\s*:\s*(.+)$")
FLD_SPC_RE = C(r"^(RECEIPT|IMPACT|FIX|VERIFY)\s+([A-Z0-9_-]+)\s*:\s*(.+)$")
A4_RE = C(r"^AREA:?\s+([^|]+?)\s*\|\s*(ready|blocked|insufficient_evidence|not_assessed)\s*\|\s*(ready|needs_work|blocked|not_assessed)\s*\|\s*(.+)$", re.I)
A3_RE = C(r"^AREA:?\s+([^|]+?)\s*\|\s*(ready|needs_work|blocked|not_assessed|insufficient_evidence)\s*\|\s*(.+)$", re.I)
COV_RE = C(r"^COVERAGE:?\s+([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*(.+)$")
GAP_RE = C(r"^GAP:?\s+([^|:]+?)\s*[|:]\s*(.+)$")
SCR_RE = C(r"(?i)(?:\b\d{1,3}(?:\.\d+)?\s*/\s*100\b|\b(?:health|account)\s+score\s*[:=]?\s*\d+|\boverall\s+grade\s*[:=]\s*[A-F][+-]?\b)")
WST_RE = C(r"(?i)(?:[\$£€₹]\s*\d|\b(?:USD|GBP|EUR|AUD|CAD|INR)\s*\d|\b\d+(?:\.\d+)?x\s*(?:roas|poas)\b|\bwaste\s*[:=]?\s*[\$£€₹]?\d)")
TRK_RE = C(r"(?i)(track|pixel|capi|gtm|signal|recon|tag|conv|dedup|redirect|gclid|fbclid|utm|purchase|order)")
_ikey = lambda i: (str(i.get("severity", "")), str(i.get("code", "")), str(i.get("target") or i.get("file") or i.get("url") or ""))
_sig = lambda v: bool(v and v.strip().lower() not in ("no", "false", "none", "off", "0"))


def _issues(s):
  out = [x for k in ("issues", "findings") if isinstance(s.get(k), list) for x in s[k]]
  for k in ("files", "ads", "urls"):
    if isinstance(s.get(k), list): out.extend(x for e in s[k] if isinstance(e, dict) and isinstance(e.get("issues"), list) for x in e["issues"])
  return out


def diff_snapshots(before_path, after_path):
  for p in (before_path, after_path):
    if not Path(p).is_file(): return {"error": f"File not found: {p}"}
  try:
    bi, ai = _issues(json.loads(Path(before_path).read_text("utf-8"))), _issues(json.loads(Path(after_path).read_text("utf-8")))
  except (json.JSONDecodeError, OSError) as e:
    return {"error": f"Invalid snapshot JSON: {e}"}
  bc, ac = Counter(_ikey(i) for i in bi), Counter(_ikey(i) for i in ai); res, rem, nw = [], [], []
  for k in sorted(set(bc) | set(ac)):
    b, a = bc[k], ac[k]
    mk = lambda src, ky, v: {"severity": k[0], "code": k[1], "target": k[2], ky: v, "message": next(i for i in src if _ikey(i) == k).get("message", "")}
    if min(b, a): rem.append(mk(ai, "count", min(b, a)))
    if b > a: res.append(mk(bi, "delta", b - a))
    elif a > b: nw.append(mk(ai, "delta", a - b))
  return {"before_total": len(bi), "after_total": len(ai), "resolved_count": sum(r["delta"] for r in res), "remaining_count": sum(r["count"] for r in rem), "new_count": sum(n["delta"] for n in nw), "resolved": res, "remaining": rem, "new": nw}


def parse_ledger(audit_dir):
  lp = Path(audit_dir) / "ledger.txt"
  if not lp.is_file(): return {"error": f"Missing {lp}"}
  meta = {k: None for k in ("mode", "model", "target", "signal_stop", "summary", "decision")}
  fnds, areas, cov, gaps, decs, ints, bad = {}, [], [], [], [], [], []
  cur_fid = None
  for ln, raw in enumerate(lp.read_text("utf-8", errors="replace").splitlines(), 1):
    line = raw.strip()
    if not line or line.startswith("#"): continue
    m_hdr = re.match(r"^(MODE|MODEL|TARGET|SIGNAL_STOP|SUMMARY|DECISION)\s*[: ]\s*(.+)$", line)
    if m_hdr and not (m_hdr.group(1) == "DECISION" and ("|" in m_hdr.group(2) or ":" in m_hdr.group(2))):
      hd, val = m_hdr.group(1), m_hdr.group(2).strip()
      k = hd.lower()
      meta[k] = val.lower() if k in ("mode", "model", "decision") else val
    elif line.startswith("INTERVENTION"):
      ints.append(line.split(":", 1)[-1].strip() if ":" in line else line[12:].strip())
    elif line.startswith("FINDING"):
      mp, ms = FIND_PIPE_RE.match(line), FIND_SPC_RE.match(line)
      if mp:
        fid, sev, area, msg = mp.group(1), mp.group(2).lower(), mp.group(3).strip(), mp.group(4).strip()
        if fid in fnds: bad.append(f"L{ln}: DUP FINDING {fid}")
        else:
          fnds[fid] = {"id": fid, "severity": sev, "provenance": None, "location": area, "title": msg, "receipts": [], "provs": [], "impact": None, "fix": None, "verify": None}
          cur_fid = fid
      elif ms:
        fid, sev, prov, loc, msg = ms.groups()
        if fid in fnds: bad.append(f"L{ln}: DUP FINDING {fid}")
        else:
          fnds[fid] = {"id": fid, "severity": sev, "provenance": prov, "location": loc, "title": msg, "receipts": [], "provs": [prov], "impact": None, "fix": None, "verify": None}
          cur_fid = fid
      else: bad.append(f"L{ln}: BAD FINDING")
    elif re.match(r"^(RECEIPT|IMPACT|FIX|VERIFY)\b", line):
      ms = FLD_SPC_RE.match(line)
      if ms and ms.group(2) in fnds:
        hd, fid, val = ms.group(1), ms.group(2), ms.group(3).strip()
        if hd == "RECEIPT": fnds[fid]["receipts"].append(val)
        else: fnds[fid][hd.lower()] = val
      elif (mc := re.match(r"^(RECEIPT|IMPACT|FIX|VERIFY):\s*(.+)$", line)) and cur_fid:
        hd, val = mc.group(1), mc.group(2).strip()
        if hd == "RECEIPT":
          if "|" in val:
            ptag, ev = [x.strip() for x in val.split("|", 1)]
            ptag_u = ptag.upper()
            if ptag_u in PROVS:
              fnds[cur_fid]["provs"].append(ptag_u)
              if not fnds[cur_fid]["provenance"]: fnds[cur_fid]["provenance"] = ptag_u
            fnds[cur_fid]["receipts"].append(f"{ptag}: {ev}")
          else:
            fnds[cur_fid]["receipts"].append(val)
        else:
          fnds[cur_fid][hd.lower()] = val
      else:
        bad.append(f"L{ln}: BAD {line.split()[0]}")
    elif line.startswith("AREA"):
      if m4 := A4_RE.match(line): areas.append({"name": m4.group(1).strip(), "gate": m4.group(2).lower(), "health": m4.group(3).lower(), "notes": m4.group(4).strip()})
      elif m3 := A3_RE.match(line):
        st = m3.group(2).lower()
        areas.append({"name": m3.group(1).strip(), "gate": st if st in ("blocked", "insufficient_evidence", "not_assessed") else "ready", "health": "not_assessed" if st == "insufficient_evidence" else st, "notes": m3.group(3).strip()})
      else: bad.append(f"L{ln}: BAD AREA")
    elif line.startswith("COVERAGE"):
      if m := COV_RE.match(line): cov.append({"surface": m.group(1).strip(), "scope": m.group(2).strip(), "limitations": m.group(3).strip()})
      else: bad.append(f"L{ln}: BAD COVERAGE")
    elif line.startswith("GAP"):
      if m := GAP_RE.match(line): gaps.append({"surface": m.group(1).strip(), "reason": m.group(2).strip()})
      else: bad.append(f"L{ln}: BAD GAP")
    elif line.startswith("DECISION"):
      if m := re.match(r"^DECISION:?\s+([^|:]+?)\s*[|:]\s*(.+)$", line): decs.append({"topic": m.group(1).strip(), "choice": m.group(2).strip()})
      else: bad.append(f"L{ln}: BAD DECISION")
    else: bad.append(f"L{ln}: UNKNOWN: {line[:40]}")
  return {**meta, "findings": fnds, "areas": areas, "coverage": cov, "gaps": gaps, "decisions": decs, "interventions": ints, "bad_lines": bad}


def check_ledger(audit_dir):
  p = parse_ledger(Path(audit_dir))
  if "error" in p: return False, [p["error"]], p
  errs = list(p["bad_lines"])
  if p["mode"] not in MODES: errs.append(f"NO MODE: {'|'.join(sorted(MODES))}")
  if p["model"] and p["model"] not in MODELS: errs.append(f"BAD MODEL: {p['model']}")
  if not p["target"]: errs.append("NO TARGET")
  if not p["summary"]: errs.append("NO SUMMARY")
  if not p["coverage"]: errs.append("COVERAGE GATE: missing COVERAGE")
  if not p["areas"]: errs.append("NO AREA")
  if p["decision"] and p["decision"] not in GATES: errs.append(f"GATE MISMATCH: invalid DECISION '{p['decision']}'")
  for w, t in [("SUMMARY", p["summary"] or ""), ("DECISION", p["decision"] or "")] + [(f"AREA({a['name']})", a["notes"]) for a in p["areas"]] + [(f"DEC({d['topic']})", d["choice"]) for d in p["decisions"]] + [(f"FIND({k})", f["title"]) for k, f in p["findings"].items()]:
    if SCR_RE.search(t): errs.append(f"SYNTHETIC SCORE ({w}): {t[:50]}")
  fnds = p["findings"]; blks = {k for k, f in fnds.items() if f["severity"] == "blocker"}
  for k, f in fnds.items():
    if not f["receipts"]: errs.append(f"NO RECEIPT {k}")
    provs = set(f.get("provs") or ([f["provenance"]] if f["provenance"] else []))
    if f["severity"] == "blocker" and not (provs - {"INFERRED"}):
      errs.append(f"BLOCKER UNPROVEN {k}")
    if f["severity"] in ("blocker", "high"):
      if not f["fix"]: errs.append(f"NO FIX {k}")
      if not f["verify"]: errs.append(f"NO VERIFY {k}")
  has_blk = any(a["gate"] == "blocked" for a in p["areas"])
  if _sig(p["signal_stop"]):
    if not blks or not any(TRK_RE.search(fnds[b]["location"] + " " + fnds[b]["title"]) for b in blks):
      errs.append("SIGNAL STOP VIOLATION: needs tracking/measurement blocker")
    if p["decision"] == "ready":
      errs.append("SIGNAL STOP VIOLATION: DECISION cannot be READY")
    for k, f in fnds.items():
      if not TRK_RE.search(f["location"] + " " + f["title"]) and f["impact"] and WST_RE.search(f["impact"]) and not re.match(r"(?i)^(deferred|contingent|blocked)\b", f["impact"]):
        errs.append(f"SIGNAL STOP VIOLATION ({k})")
    if any(a["gate"] == "ready" for a in p["areas"]) and not has_blk: errs.append("SIGNAL STOP VIOLATION: tracking AREA must be blocked")
  if blks and not has_blk: errs.append(f"GATE MISMATCH: {','.join(sorted(blks))}")
  assessed = [a for a in p["areas"] if a["gate"] != "not_assessed"]
  if p["areas"] and p["coverage"] and not assessed:
    errs.append("COVERAGE GATE: all AREAs not_assessed")
  expected_gate = "blocked" if (blks or _sig(p["signal_stop"])) else ("insufficient_evidence" if (p["areas"] and (len(assessed) * 2 < len(p["areas"]) or any(a["gate"] == "insufficient_evidence" for a in p["areas"]))) else "ready")
  if p["decision"] and p["decision"] != expected_gate:
    errs.append(f"GATE MISMATCH: DECISION={p['decision']} expected={expected_gate}")
  gl = {g["surface"].lower() for g in p["gaps"]}
  for a in p["areas"]:
    cited = [b for b in blks if re.search(rf"\b{re.escape(b)}\b", a["notes"])]
    if a["gate"] == "blocked" and not cited and not any(fnds[b]["location"].lower() == a["name"].lower() for b in blks):
      errs.append(f"GATE MISMATCH ({a['name']})")
    if (a["health"] == "ready" or (a["gate"] == "ready" and a["health"] != "needs_work")) and (cited or any(fnds[b]["location"].lower() == a["name"].lower() for b in blks)):
      errs.append(f"READY AREA CITES BLOCKER ({a['name']}): {','.join(cited) or a['name']}")
    if a["health"] == "ready" and a["name"].lower() in gl: errs.append(f"COVERAGE GATE ({a['name']})")
  return not errs, errs, p


def render_report(audit_dir):
  ok, errs, p = check_ledger(audit_dir)
  if not ok: raise ValueError("Ledger failed check:\n" + "\n".join(errs))
  om = {"blocker": 0, "high": 1, "medium": 2, "low": 3, "info": 4}
  fnds = sorted(p["findings"].values(), key=lambda f: (om[f["severity"]], f["id"]))
  c, sig = Counter(f["severity"] for f in fnds), _sig(p["signal_stop"])
  assessed = [a for a in p["areas"] if a["gate"] != "not_assessed"]
  gate = (p["decision"] or ("blocked" if (c["blocker"] or sig) else ("insufficient_evidence" if (p["areas"] and (len(assessed) * 2 < len(p["areas"]) or any(a["gate"] == "insufficient_evidence" for a in p["areas"]))) else "ready"))).upper()
  md = f", model: `{p['model']}`" if p["model"] else ""
  L = [f"# Ads Receipts Report — {p['target']}", "", f"**Spend Readiness Gate: {gate}** — {c['blocker']} blocker, {c['high']} high, {c['medium']} medium, {c['low']} low, {c['info']} info (mode: `{p['mode']}`{md}).", ""]
  if sig: L += [f"> **SIGNAL-QUALITY STOP ACTIVE:** `{p['signal_stop']}` — repair tracking first.", ""]
  L += [p["summary"], "", "## Area Health", "", "| Area | Gate | Health | Notes |", "| --- | --- | --- | --- |"]
  L += [f"| {a['name']} | {'**Blocked**' if a['gate']=='blocked' else a['gate'].replace('_',' ').title()} | {a['health'].replace('_',' ').title()} | {a['notes']} |" for a in p["areas"]]
  L += ["", "## Coverage & Limitations", "", "| Surface | Scope | Limitations |", "| --- | --- | --- |"] + [f"| {x['surface']} | {x['scope']} | {x['limitations']} |" for x in p["coverage"]]
  L += ["", "### Not Verified / Blind Spots", ""] + ([f"- **{g['surface']}:** {g['reason']}" for g in p["gaps"]] or ["- None."])
  if p["interventions"]: L += ["", "## Intervention Memory", ""] + [f"- {x}" for x in p["interventions"]]
  if p["decisions"]: L += ["", "## Decisions", ""] + [f"- **{d['topic']}:** {d['choice']}" for d in p["decisions"]]
  for lbl, sk in (("Blockers", "blocker"), ("High Priority", "high"), ("Medium Priority", "medium")):
    if bkt := [f for f in fnds if f["severity"] == sk]:
      L += ["", f"## {lbl}", ""]
      for f in bkt:
        prov = f["provenance"] or "OBSERVED"
        L += [f"### {f['id']}: {f['title']}", f"`{f['location']}` · `{f['severity']}` · `{prov}`", ""] + [f"- **Receipt:** {r}" for r in f["receipts"]]
        L += [f"- **{lb}:** `{f[k]}`" if k == "verify" else f"- **{lb}:** {f[k]}" for k, lb in (("impact", "Impact"), ("fix", "Fix"), ("verify", "Verify")) if f[k]] + [""]
  if minor := [f for f in fnds if f["severity"] in ("low", "info")]:
    L += ["## Low & Info", ""] + [f"- **{f['id']}** (`{f['severity']}`, `{f['provenance'] or 'OBSERVED'}`, `{f['location']}`): {f['title']} — {f['receipts'][0] if f['receipts'] else ''}" for f in minor] + [""]
  L.append(f"**Reconciled:** {len(fnds)} findings across {len(p['areas'])} areas.")
  out = "\n".join(L) + "\n"; (Path(audit_dir) / "REPORT.md").write_text(out, "utf-8"); return out
