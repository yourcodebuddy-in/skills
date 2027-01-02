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
CANONICAL_AREAS = {
    "Media Hygiene & Delivery",
    "Sync & Timing",
    "Audio Mastering",
    "Captions & Accessibility",
    "Visual Framing & Color",
    "Editorial Craft & Pacing",
    "Timeline & NLE Handoff",
    "Security, Privacy & Rights",
}
_MEDIA_STOP_TOKENS = (
    "AUDIO_DEAD_CHANNEL",
    "AUDIO_PHASE_INVERTED",
    "AUDIO_NAN_INF",
    "DTS_NON_MONOTONIC",
    "BLOCKED_JXL_MAGIC",
    "BITSTREAM_DECODE_ERROR",
    "PROMPT_INJECTION_",
    "BIDI_OVERRIDE_CONTROL",
    "UNICODE_TAG_SMUGGLING",
    "SOURCE_VFR_DETECTED",
    "PACKET_PROBE_FAILED",
)

# Match synthetic /100 scores while exempting factual denominator units (e.g. "0/100 frames", "12/100 cues").
_SYNTHETIC_SCORE_RE = re.compile(
    r"\b\d+(?:\.\d+)?\s*/\s*100\b(?!\s*(?:frames?|cues?|clips?|samples?|ms|px|mb|gb|kb|files?|items?|tracks?|sec(?:ond)?s?)\b)",
    re.I,
)


def _has_active_media_stop_token(text: str) -> bool:
    for tok in _MEDIA_STOP_TOKENS:
        for m in re.finditer(re.escape(tok), text):
            pre = text[max(0, m.start() - 16):m.start()].lower()
            post = text[m.end():min(len(text), m.end() + 12)].lower()
            if re.search(r"(?:no|zero|0)\s+$", pre) or re.match(r"^\s*[:=]\s*0\b", post):
                continue
            return True
    return False


def _fingerprint(finding: dict[str, Any], target_file: str | None = None) -> str:
    code = str(finding.get("code", "UNKNOWN"))
    cue = str(finding.get("cue", ""))
    src = str(finding.get("source", finding.get("file", "")))
    # For single-file verify receipts, normalize top-level target filename so renamed renders (v1.mp4 -> v2.mp4) match!
    if target_file and finding.get("source") is None and finding.get("file") == target_file:
        src_base = ""
    else:
        src_base = os.path.basename(src)
    return f"{code}:{src_base}:{cue}"


def _receipt_has_c2pa(receipt: dict[str, Any]) -> bool:
    mets = receipt.get("metrics") or {}
    if mets.get("has_c2pa_box"):
        return True
    for f in receipt.get("findings") or []:
        if isinstance(f, dict) and f.get("code") == "UPSTREAM_C2PA_PRESENT":
            return True
    for finfo in receipt.get("files") or []:
        if isinstance(finfo, dict) and ((finfo.get("container") or {}).get("has_c2pa_box")):
            return True
    return False


def _esc_md(val: str) -> str:
    return val.replace("|", "\\|").replace("\n", " ")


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

    def _bucket(receipt: dict[str, Any]) -> dict[str, list[dict[str, Any]]]:
        tfile = receipt.get("file") if isinstance(receipt.get("file"), str) else None
        if not tfile:
            files_arr = receipt.get("files")
            if isinstance(files_arr, list) and len(files_arr) == 1 and isinstance(files_arr[0], dict):
                p0 = files_arr[0].get("path")
                if isinstance(p0, str):
                    tfile = p0
        out: dict[str, list[dict[str, Any]]] = {}
        for f in receipt.get("findings") or []:
            if isinstance(f, dict):
                out.setdefault(_fingerprint(f, target_file=tfile), []).append(f)
        for v in out.values():
            v.sort(key=lambda x: (-SEV_RANK.get(str(x.get("severity", "info")), 0), str(x.get("detail", ""))))
        return out

    b_map = _bucket(b)
    a_map = _bucket(a)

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

    c2pa_before = _receipt_has_c2pa(b)
    c2pa_after = _receipt_has_c2pa(a)
    if c2pa_before and not c2pa_after:
        new_reg.append({
            "code": "C2PA_PROVENANCE_STRIPPED",
            "severity": "high",
            "detail": "Upstream C2PA provenance box was present in 'before' receipt and stripped in 'after' output; re-sign with c2patool or log explicit disclosure",
        })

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
        "c2pa_before": c2pa_before,
        "c2pa_after": c2pa_after,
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
    duplicate_headers: list[str] = []
    unknown_lines: list[tuple[int, str]] = []
    coverage: list[list[str]] = []
    gaps: list[list[str]] = []
    areas: list[list[str]] = []
    findings: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None

    for lineno, raw in enumerate(text.splitlines(), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            unknown_lines.append((lineno, line[:120]))
            continue
        key, val = [p.strip() for p in line.split(":", 1)]
        ku = key.upper()
        if ku in ("MODE", "PROFILE", "TARGET", "MEDIA_STOP", "DECISION", "SUMMARY"):
            if ku in headers:
                duplicate_headers.append(ku)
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
        else:
            unknown_lines.append((lineno, line[:120]))

    return {
        "headers": headers,
        "duplicate_headers": duplicate_headers,
        "unknown_lines": unknown_lines,
        "coverage": coverage,
        "gaps": gaps,
        "areas": areas,
        "findings": findings,
    }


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

    # Reject duplicate headers and unrecognized/typo'd lines (e.g. FINDNG:)
    for dup in parsed["duplicate_headers"]:
        errors.append({"code": "DUPLICATE_HEADER", "detail": f"Duplicate header key: {dup}"})
    for lineno, snippet in parsed["unknown_lines"]:
        errors.append({"code": "UNKNOWN_LEDGER_LINE", "detail": f"Line {lineno} has unrecognized key or syntax: {snippet!r}"})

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

    # Scan non-comment lines of ledger (headers, areas, findings) for banned /100 synthetic scores
    non_comment_ledger = "\n".join(ln for ln in raw_ledger.splitlines() if not ln.lstrip().startswith("#"))
    if _SYNTHETIC_SCORE_RE.search(non_comment_ledger):
        errors.append({"code": "SYNTHETIC_SCORE_BANNED", "detail": "Synthetic /100 scores are banned anywhere in ledger.txt; use binary Gate + Area Health"})

    # Require explicit coverage and blind-spot disclosure lines
    if not parsed["coverage"]:
        errors.append({"code": "MISSING_COVERAGE", "detail": "Ledger must include at least one COVERAGE line recording executed verification commands"})
    if not parsed["gaps"]:
        errors.append({"code": "MISSING_GAP", "detail": "Ledger must include at least one GAP line disclosing unverified checks/blind spots"})

    # Validate canonical 8 areas
    area_map: dict[str, str] = {}
    for row in parsed["areas"]:
        if len(row) < 3 or row[1] not in VALID_AREA_STATUS:
            errors.append({"code": "BAD_AREA", "detail": f"Malformed AREA line: {' | '.join(row)}"})
            continue
        if row[0] not in CANONICAL_AREAS:
            errors.append({"code": "UNKNOWN_AREA", "detail": f"Area {row[0]!r} is not one of the 8 canonical areas: {sorted(CANONICAL_AREAS)}"})
            continue
        if row[0] in area_map:
            errors.append({"code": "DUPLICATE_AREA", "detail": f"Duplicate AREA entry: {row[0]!r}"})
            continue
        area_map[row[0]] = row[1]
    if not area_map:
        errors.append({"code": "MISSING_AREAS", "detail": "Ledger must include valid AREA lines from the 8 canonical areas"})

    # Validate findings
    seen_ids: set[str] = set()
    blockers: list[dict[str, Any]] = []
    highs: list[dict[str, Any]] = []
    has_media_stop_finding = False
    for f in parsed["findings"]:
        fid = f["id"]
        if not fid or fid in seen_ids:
            errors.append({"code": "DUPLICATE_ID", "detail": f"Missing or duplicate FINDING id: {fid!r}"})
        seen_ids.add(fid)
        if f["severity"] not in VALID_SEVS:
            errors.append({"code": "BAD_SEVERITY", "detail": f"Finding {fid} invalid severity: {f['severity']}"})
        if f["area"] not in CANONICAL_AREAS:
            errors.append({"code": "UNKNOWN_AREA", "detail": f"Finding {fid} area {f['area']!r} is not one of the 8 canonical areas"})
        if f["receipt_tag"] not in VALID_TAGS:
            errors.append({"code": "BAD_RECEIPT_TAG", "detail": f"Finding {fid} invalid RECEIPT tag: {f['receipt_tag']}"})
        if not f["receipt"] or not f["impact"] or not f["fix"] or not f["verify"]:
            errors.append({"code": "MISSING_FINDING_FIELD", "detail": f"Finding {fid} missing RECEIPT/IMPACT/FIX/VERIFY"})
        blob = f"{f['title']} {f['receipt']}"
        if f["severity"] == "blocker":
            blockers.append(f)
            if f["receipt_tag"] == "INFERRED":
                errors.append({"code": "BLOCKER_UNPROVEN", "detail": f"Blocker {fid} cannot use INFERRED provenance"})
            if f["area"] not in area_map or area_map[f["area"]] != "BLOCKED":
                errors.append({"code": "GATE_MISMATCH", "detail": f"Blocker {fid} area '{f['area']}' must be declared in AREA table with status BLOCKED"})
            if _has_active_media_stop_token(blob):
                has_media_stop_finding = True
        elif f["severity"] == "high":
            highs.append(f)
            if _has_active_media_stop_token(blob):
                has_media_stop_finding = True

    dec = h.get("DECISION", "")
    mstop = h.get("MEDIA_STOP", "NO")
    if mstop == "YES":
        if (not blockers and not has_media_stop_finding) or dec == "READY":
            errors.append({"code": "MEDIA_STOP_MISMATCH", "detail": "MEDIA_STOP: YES requires >=1 blocker or media-stop finding (e.g. VFR) and forbids DECISION: READY"})
    elif has_media_stop_finding:
        errors.append({"code": "MEDIA_STOP_MISMATCH", "detail": "MEDIA_STOP: NO contradicts active MEDIA_STOP finding(s) in ledger"})

    if blockers and dec != "BLOCKED":
        errors.append({"code": "GATE_MISMATCH", "detail": f"{len(blockers)} blocker(s) present; DECISION must be BLOCKED (got {dec})"})
    elif not blockers:
        denom_areas = max(len(area_map), len(CANONICAL_AREAS))
        assessed = sum(1 for st in area_map.values() if st != "NOT_ASSESSED")
        blocked_areas = [name for name, st in area_map.items() if st == "BLOCKED"]
        needs_work_areas = [name for name, st in area_map.items() if st == "NEEDS_WORK"]
        has_blocking_or_needs_work = bool(blocked_areas or needs_work_areas or highs or mstop == "YES")
        if dec == "BLOCKED" and not has_blocking_or_needs_work:
            errors.append({"code": "GATE_MISMATCH", "detail": "DECISION is BLOCKED with zero blockers, zero high findings, and zero NEEDS_WORK areas"})
        elif dec == "READY" and has_blocking_or_needs_work:
            errors.append({
                "code": "GATE_MISMATCH",
                "detail": f"DECISION cannot be READY with BLOCKED areas ({blocked_areas}), NEEDS_WORK areas ({needs_work_areas}), or high findings ({len(highs)})",
            })
        elif (assessed / denom_areas) < 0.5 and dec != "INSUFFICIENT_EVIDENCE" and not has_blocking_or_needs_work:
            errors.append({"code": "COVERAGE_GATE_MISMATCH", "detail": f"Only {assessed}/{denom_areas} canonical areas assessed (<50%); DECISION must be INSUFFICIENT_EVIDENCE"})

    # Cross-check on-disk verify.json / probe.json when present in <work-dir>
    verify_path = os.path.join(work_dir, "verify.json")
    verify_status = None
    if os.path.isfile(verify_path):
        try:
            with open(verify_path, "r", encoding="utf-8") as fh:
                vobj = json.loads(fh.read())
            verify_status = vobj.get("status")
            if verify_status != "READY" and dec == "READY":
                errors.append({"code": "VERIFY_RECEIPT_MISMATCH", "detail": f"verify.json reports status={verify_status} but ledger claims DECISION: READY"})
            elif verify_status == "BLOCKED" and dec != "BLOCKED":
                errors.append({"code": "VERIFY_RECEIPT_MISMATCH", "detail": f"verify.json reports status=BLOCKED; ledger DECISION must be BLOCKED (got {dec})"})
        except Exception as exc:
            errors.append({"code": "VERIFY_RECEIPT_CORRUPT", "detail": f"Could not parse verify.json in work_dir: {exc}"})

    probe_path = os.path.join(work_dir, "probe.json")
    if os.path.isfile(probe_path) and verify_status != "READY":
        try:
            with open(probe_path, "r", encoding="utf-8") as fh:
                pobj = json.loads(fh.read())
            if pobj.get("media_stop") is True and mstop == "NO":
                errors.append({"code": "PROBE_MEDIA_STOP_UNRESOLVED", "detail": "probe.json flagged media_stop=True without a passing verify.json; cannot sign off MEDIA_STOP: NO"})
        except Exception as exc:
            errors.append({"code": "PROBE_RECEIPT_CORRUPT", "detail": f"Could not parse probe.json in work_dir: {exc}"})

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
        lines.append(f"| {_esc_md(row[0])} | `{_esc_md(row[1])}` | {_esc_md(row[2])} |")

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
