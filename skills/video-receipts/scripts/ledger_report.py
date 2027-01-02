"""SARIF-fingerprinted diff, strict ledger validator, and Delivery Readiness Report renderer."""

from __future__ import annotations

import hashlib
import json
import os
import re
from typing import Any

from security_text import canonical_jcs, lint_untrusted_text, scan_secrets_pii

VALID_MODES = {"cut", "reframe", "sync", "motion", "audio-captions", "nle-handoff", "audit", "rescue"}
VALID_PROFILES = {"youtube-long", "vertical-short", "saas-demo", "motion-explainer", "vlog-montage", "paid-ad-ugc", "podcast-audio"}
VALID_DECISIONS = {"READY", "BLOCKED", "INSUFFICIENT_EVIDENCE"}
VALID_AREA_STATUS = {"READY", "NEEDS_WORK", "BLOCKED", "NOT_ASSESSED"}
VALID_SEVS = {"blocker", "high", "medium", "low", "info"}
SEV_RANK = {"info": 0, "low": 1, "medium": 2, "high": 3, "blocker": 4}
VALID_TAGS = {"FFPROBE", "FFMPEG", "AUDIO", "SUBTITLE", "FRAME", "PLAN", "SCRIPT", "DIFF", "INFERRED"}

_SYNTHETIC_SCORE_RE = re.compile(r"\b\d+(?:\.\d+)?\s*/\s*100\b")


def _fingerprint(finding: dict[str, Any]) -> str:
    code = str(finding.get("code", "UNKNOWN"))
    cue = str(finding.get("cue", ""))
    src = str(finding.get("source", finding.get("file", "")))
    return f"{code}:{os.path.basename(src)}:{cue}"


def run_diff(before_path: str, after_path: str) -> dict[str, Any]:
    """Compare two video.py JSON receipts and detect resolved defects, new occurrences, and severity regressions."""
    loaded: list[dict[str, Any]] = []
    for p in (before_path, after_path):
        if not os.path.isfile(p):
            return {"status": "ERROR", "errors": [{"code": "FILE_NOT_FOUND", "detail": p}]}
        try:
            with open(p, "r", encoding="utf-8") as fh:
                obj = json.loads(fh.read())
        except (OSError, json.JSONDecodeError) as exc:
            return {"status": "ERROR", "errors": [{"code": "JSON_PARSE_ERROR", "detail": f"{p}: {exc}"}]}
        if not isinstance(obj, dict):
            return {"status": "ERROR", "errors": [{"code": "BAD_RECEIPT_JSON", "detail": f"{p}: expected JSON object"}]}
        loaded.append(obj)
    b, a = loaded

    def _bucket(items: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
        out: dict[str, list[dict[str, Any]]] = {}
        for f in items:
            if isinstance(f, dict):
                out.setdefault(_fingerprint(f), []).append(f)
        for v in out.values():
            v.sort(key=lambda x: (-SEV_RANK.get(str(x.get("severity", "info")), 0), str(x.get("detail", ""))))
        return out

    b_map = _bucket(b.get("findings") or [])
    a_map = _bucket(a.get("findings") or [])

    resolved: list[dict[str, Any]] = []
    unchanged: list[dict[str, Any]] = []
    new_reg: list[dict[str, Any]] = []

    for key in sorted(set(b_map.keys()) | set(a_map.keys())):
        bl = b_map.get(key, [])
        al = a_map.get(key, [])
        shared = min(len(bl), len(al))
        for i in range(shared):
            b_rank = SEV_RANK.get(str(bl[i].get("severity", "info")), 0)
            a_rank = SEV_RANK.get(str(al[i].get("severity", "info")), 0)
            if a_rank > b_rank:
                esc = dict(al[i])
                esc["escalated_from"] = bl[i].get("severity")
                new_reg.append(esc)
            else:
                unchanged.append(al[i])
        if len(bl) > shared:
            resolved.extend(bl[shared:])
        if len(al) > shared:
            new_reg.extend(al[shared:])

    b_hyg = ((b.get("metrics") or {}).get("audio") or {}).get("hygiene") or {}
    a_hyg = ((a.get("metrics") or {}).get("audio") or {}).get("hygiene") or {}
    metric_deltas = {
        "before_status": b.get("status"),
        "after_status": a.get("status"),
        "before_blockers": (b.get("counts") or {}).get("blocker", 0),
        "after_blockers": (a.get("counts") or {}).get("blocker", 0),
        "lufs_before": b_hyg.get("integrated_lufs"),
        "lufs_after": a_hyg.get("integrated_lufs"),
        "tp_before": b_hyg.get("true_peak_dbtp"),
        "tp_after": a_hyg.get("true_peak_dbtp"),
    }
    return {
        "status": "REGRESSION" if any(f.get("severity") in ("blocker", "high") for f in new_reg) else "OK",
        "resolved_count": len(resolved),
        "unchanged_count": len(unchanged),
        "new_regression_count": len(new_reg),
        "resolved": resolved,
        "unchanged": unchanged,
        "new_regressions": new_reg,
        "metric_deltas": metric_deltas,
    }


def parse_ledger(text: str) -> dict[str, Any]:
    headers: dict[str, str] = {}
    coverage: list[list[str]] = []
    gaps: list[list[str]] = []
    areas: list[list[str]] = []
    findings: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            continue
        key, val = [p.strip() for p in line.split(":", 1)]
        ku = key.upper()
        if ku in ("MODE", "PROFILE", "TARGET", "MEDIA_STOP", "DECISION", "SUMMARY"):
            headers[ku] = val
        elif ku == "COVERAGE":
            coverage.append([p.strip() for p in val.split("|", 2)])
        elif ku == "GAP":
            gaps.append([p.strip() for p in val.split("|", 2)])
        elif ku == "AREA":
            areas.append([p.strip() for p in val.split("|", 2)])
        elif ku == "FINDING":
            parts = [p.strip() for p in val.split("|", 3)]
            current = {
                "id": parts[0] if len(parts) > 0 else "",
                "severity": parts[1].lower() if len(parts) > 1 else "",
                "area": parts[2] if len(parts) > 2 else "",
                "title": parts[3] if len(parts) > 3 else "",
                "receipt_tag": "",
                "receipt": "",
                "impact": "",
                "fix": "",
                "verify": "",
            }
            findings.append(current)
        elif current is not None and ku in ("RECEIPT", "IMPACT", "FIX", "VERIFY"):
            if ku == "RECEIPT":
                rparts = [p.strip() for p in val.split("|", 1)]
                current["receipt_tag"] = rparts[0].upper()
                current["receipt"] = rparts[1] if len(rparts) > 1 else ""
            else:
                current[ku.lower()] = val

    return {"headers": headers, "coverage": coverage, "gaps": gaps, "areas": areas, "findings": findings}


def run_check(work_dir: str) -> dict[str, Any]:
    """Validate <work-dir>/ledger.txt against binary Delivery Readiness Gate & evidence rules."""
    ledger_path = os.path.join(work_dir, "ledger.txt")
    errors: list[dict[str, str]] = []
    if not os.path.exists(ledger_path):
        return {"status": "FAIL", "errors": [{"code": "MISSING_LEDGER", "detail": f"Not found: {ledger_path}"}]}

    with open(ledger_path, "r", encoding="utf-8") as fh:
        raw_ledger = fh.read()
    parsed = parse_ledger(raw_ledger)
    h = parsed["headers"]

    # Block passive report exfiltration beacons (external Markdown/HTML images) and prompt-injection payloads
    for sf in lint_untrusted_text(raw_ledger, source="ledger.txt"):
        if sf["code"].startswith(("PROMPT_INJECTION_EXFIL", "UNICODE_TAG_", "BIDI_OVERRIDE_", "BASE64_PROMPT_INJECTION_")):
            errors.append({"code": sf["code"], "detail": sf["detail"]})
    for sf in scan_secrets_pii(raw_ledger, source="ledger.txt"):
        errors.append({"code": sf["code"], "detail": sf["detail"]})

    for req in ("MODE", "PROFILE", "TARGET", "MEDIA_STOP", "DECISION", "SUMMARY"):
        if not h.get(req):
            errors.append({"code": "BAD_HEADER", "detail": f"Missing required header: {req}"})

    if h.get("MODE") and h["MODE"] not in VALID_MODES:
        errors.append({"code": "BAD_HEADER", "detail": f"Invalid MODE: {h['MODE']}"})
    if h.get("PROFILE") and h["PROFILE"] not in VALID_PROFILES:
        errors.append({"code": "BAD_HEADER", "detail": f"Invalid PROFILE: {h['PROFILE']}"})
    if h.get("MEDIA_STOP") and h["MEDIA_STOP"] not in ("YES", "NO"):
        errors.append({"code": "BAD_HEADER", "detail": f"MEDIA_STOP must be YES or NO, got {h['MEDIA_STOP']}"})
    if h.get("DECISION") and h["DECISION"] not in VALID_DECISIONS:
        errors.append({"code": "BAD_HEADER", "detail": f"Invalid DECISION: {h['DECISION']}"})

    if _SYNTHETIC_SCORE_RE.search(h.get("SUMMARY", "")) or _SYNTHETIC_SCORE_RE.search(h.get("DECISION", "")):
        errors.append({"code": "SYNTHETIC_SCORE_BANNED", "detail": "Synthetic /100 scores are banned; use binary Gate + Area Health"})

    # Validate areas
    area_map: dict[str, str] = {}
    for row in parsed["areas"]:
        if len(row) < 3 or row[1] not in VALID_AREA_STATUS:
            errors.append({"code": "BAD_AREA", "detail": f"Malformed AREA line: {' | '.join(row)}"})
            continue
        if row[0] in area_map:
            errors.append({"code": "DUPLICATE_AREA", "detail": f"Duplicate AREA entry: {row[0]!r}"})
            continue
        area_map[row[0]] = row[1]
    if not area_map:
        errors.append({"code": "MISSING_AREAS", "detail": "Ledger must include at least one valid AREA line"})

    # Validate findings
    seen_ids: set[str] = set()
    blockers: list[dict[str, Any]] = []
    for f in parsed["findings"]:
        fid = f["id"]
        if not fid or fid in seen_ids:
            errors.append({"code": "DUPLICATE_ID", "detail": f"Missing or duplicate FINDING id: {fid!r}"})
        seen_ids.add(fid)
        if f["severity"] not in VALID_SEVS:
            errors.append({"code": "BAD_SEVERITY", "detail": f"Finding {fid} invalid severity: {f['severity']}"})
        if f["receipt_tag"] not in VALID_TAGS:
            errors.append({"code": "BAD_RECEIPT_TAG", "detail": f"Finding {fid} invalid RECEIPT tag: {f['receipt_tag']}"})
        if not f["receipt"] or not f["impact"] or not f["fix"] or not f["verify"]:
            errors.append({"code": "MISSING_FINDING_FIELD", "detail": f"Finding {fid} missing RECEIPT/IMPACT/FIX/VERIFY"})
        if f["severity"] == "blocker":
            blockers.append(f)
            if f["receipt_tag"] == "INFERRED":
                errors.append({"code": "BLOCKER_UNPROVEN", "detail": f"Blocker {fid} cannot use INFERRED provenance"})
            if f["area"] not in area_map or area_map[f["area"]] != "BLOCKED":
                errors.append({"code": "GATE_MISMATCH", "detail": f"Blocker {fid} area '{f['area']}' must be declared in AREA table with status BLOCKED"})

    dec = h.get("DECISION", "")
    mstop = h.get("MEDIA_STOP", "NO")
    if mstop == "YES":
        if not blockers or dec == "READY":
            errors.append({"code": "MEDIA_STOP_MISMATCH", "detail": "MEDIA_STOP: YES requires >=1 blocker and forbids DECISION: READY"})

    if blockers and dec != "BLOCKED":
        errors.append({"code": "GATE_MISMATCH", "detail": f"{len(blockers)} blocker(s) present; DECISION must be BLOCKED (got {dec})"})
    elif not blockers:
        total_areas = len(area_map)
        assessed = sum(1 for st in area_map.values() if st != "NOT_ASSESSED")
        blocked_areas = [name for name, st in area_map.items() if st == "BLOCKED"]
        if dec == "BLOCKED":
            errors.append({"code": "GATE_MISMATCH", "detail": "DECISION is BLOCKED with zero blockers"})
        elif blocked_areas and dec == "READY":
            errors.append({"code": "GATE_MISMATCH", "detail": f"DECISION cannot be READY when AREA(s) {blocked_areas} are BLOCKED"})
        elif total_areas > 0 and (assessed / total_areas) < 0.5 and dec != "INSUFFICIENT_EVIDENCE":
            errors.append({"code": "COVERAGE_GATE_MISMATCH", "detail": f"Only {assessed}/{total_areas} areas assessed (<50%); DECISION must be INSUFFICIENT_EVIDENCE"})

    return {
        "status": "PASS" if not errors else "FAIL",
        "decision": dec,
        "media_stop": mstop,
        "finding_count": len(parsed["findings"]),
        "blocker_count": len(blockers),
        "errors": errors,
        "parsed": parsed,
    }


def run_report(work_dir: str) -> dict[str, Any]:
    """Render <work-dir>/REPORT.md and JCS hash-chained <work-dir>/receipt.json after check passes."""
    chk = run_check(work_dir)
    if chk["status"] != "PASS":
        return {"status": "FAIL", "errors": chk["errors"]}

    parsed = chk["parsed"]
    h = parsed["headers"]
    lines: list[str] = [
        f"# Video Delivery Readiness Report — {h['TARGET']}",
        "",
        f"- **Delivery Readiness Gate:** `{h['DECISION']}`",
        f"- **Media Stop:** `{h['MEDIA_STOP']}`",
        f"- **Mode / Profile:** `{h['MODE']}` / `{h['PROFILE']}`",
        f"- **Summary:** {h['SUMMARY']}",
        "",
        "## Area Health",
        "",
        "| Area | Status | Notes |",
        "| --- | --- | --- |",
    ]
    for row in parsed["areas"]:
        lines.append(f"| {row[0]} | `{row[1]}` | {row[2]} |")

    lines.extend(["", "## Findings", ""])
    if not parsed["findings"]:
        lines.append("No defects found.")
    else:
        for f in parsed["findings"]:
            lines.extend([
                f"### {f['id']} (`{f['severity']}` · {f['area']}) — {f['title']}",
                f"- **Receipt (`{f['receipt_tag']}`):** {f['receipt']}",
                f"- **Impact:** {f['impact']}",
                f"- **Fix:** {f['fix']}",
                f"- **Verify:** `{f['verify']}`",
                "",
            ])

    lines.extend(["## Coverage & Verified Receipts", ""])
    for row in parsed["coverage"]:
        lines.append(f"- **{' — '.join(row[:2])}**" + (f" *(Limit: {row[2]})*" if len(row) > 2 else ""))

    lines.extend(["", "## Not Verified / Blind Spots", ""])
    if not parsed["gaps"]:
        lines.append("- None recorded.")
    else:
        for row in parsed["gaps"]:
            lines.append(f"- **{' — '.join(row[:2])}**" + (f" → *Next:* {row[2]}" if len(row) > 2 else ""))

    report_path = os.path.join(work_dir, "REPORT.md")
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    # Emit RFC 8785 JCS canonicalized, SHA-256 hash-chained receipt.json
    receipt_path = os.path.join(work_dir, "receipt.json")
    prev_hash = None
    if os.path.exists(receipt_path):
        try:
            with open(receipt_path, "r", encoding="utf-8") as fh:
                prev_hash = json.loads(fh.read()).get("content_sha256")
        except Exception:
            prev_hash = None

    payload = {
        "schema": "video_receipt_ledger/1.0.0",
        "previous_receipt_hash": prev_hash,
        "headers": h,
        "areas": parsed["areas"],
        "findings": parsed["findings"],
        "coverage": parsed["coverage"],
        "gaps": parsed["gaps"],
    }
    digest = hashlib.sha256(canonical_jcs(payload).encode("utf-8")).hexdigest()
    payload["content_sha256"] = digest
    with open(receipt_path, "w", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")

    return {"status": "OK", "report_path": report_path, "receipt_path": receipt_path, "content_sha256": digest}
