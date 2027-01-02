"""Zero-dependency rational timeline validator (edit_plan.json, FCPXML, XMEML, OTIO) & YouTube chapters."""

from __future__ import annotations

import json
import math
import os
import re
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
from fractions import Fraction
from typing import Any

from security_text import lint_untrusted_text, scan_secrets_pii, sha256_file

MAX_OTIOZ_BYTES = 25 * 1024 * 1024  # 25 MB decompressed cap against ZIP bombs

_FCP_TIME_RE = re.compile(r"^(-?\d+)(?:/(\d+))?s$")
_BARE_FCP_DOCTYPE_RE = re.compile(r"^\s*<!DOCTYPE\s+fcpxml\s*>\s*$", re.I | re.M)
_UNSAFE_XML_DTD_RE = re.compile(r"<!(?:ENTITY|DOCTYPE\s+[^>\[]*(?:\[|SYSTEM|PUBLIC))", re.I)

VALID_DF_RATES = {Fraction(30000, 1001), Fraction(60000, 1001)}


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _parse_fcpxml_time(raw: str) -> Fraction:
    m = _FCP_TIME_RE.match((raw or "").strip())
    if not m:
        raise ValueError(f"Invalid FCPXML rational time: {raw!r}")
    num = int(m.group(1))
    den = int(m.group(2)) if m.group(2) else 1
    if den <= 0 or den > 2_147_483_647:
        raise ValueError(f"Invalid FCPXML denominator: {den}")
    return Fraction(num, den)


def _validate_edit_plan(data: dict[str, Any], findings: list[dict[str, Any]]) -> None:
    seq = data.get("sequence") or {}
    if not isinstance(seq, dict):
        findings.append({"code": "PLAN_BAD_TIMEBASE", "severity": "blocker", "detail": "sequence must be an object"})
        return
    for sk in ("name", "notes", "description"):
        if seq.get(sk):
            val = str(seq[sk])
            findings.extend(lint_untrusted_text(val, source=f"sequence.{sk}") + scan_secrets_pii(val, source=f"sequence.{sk}"))
    rate_num = seq.get("rate_num")
    rate_den = seq.get("rate_den")
    if isinstance(rate_num, bool) or isinstance(rate_den, bool) or not isinstance(rate_num, int) or not isinstance(rate_den, int) or rate_num <= 0 or rate_den <= 0:
        findings.append({"code": "PLAN_BAD_TIMEBASE", "severity": "blocker", "detail": f"sequence.rate_num/rate_den must be positive integers, got {rate_num}/{rate_den}"})
        return
    fps = Fraction(rate_num, rate_den)
    sr = int(seq.get("sample_rate") or 48000)
    if sr <= 0:
        findings.append({"code": "PLAN_BAD_TIMEBASE", "severity": "blocker", "detail": f"sequence.sample_rate must be positive, got {sr}"})
        return

    if seq.get("drop_frame") and fps not in VALID_DF_RATES:
        findings.append({
            "code": "PLAN_ILLEGAL_DROP_FRAME",
            "severity": "blocker",
            "detail": f"SMPTE ST 12-1 drop-frame is illegal at {rate_num}/{rate_den} fps (valid only for 30000/1001 and 60000/1001)",
        })

    # Assets map
    assets: dict[str, dict[str, Any]] = {}
    for a in data.get("assets") or []:
        aid = a.get("id")
        if not aid:
            findings.append({"code": "PLAN_ASSET_MISSING_ID", "severity": "blocker", "detail": "Asset missing id"})
            continue
        if aid in assets:
            findings.append({"code": "PLAN_DUPLICATE_ASSET_ID", "severity": "blocker", "detail": f"Duplicate asset id: {aid}"})
        assets[aid] = a
        uri = str(a.get("uri") or "")
        if uri and not uri.startswith("file://"):
            findings.append({"code": "PLAN_NON_FILE_URI", "severity": "medium", "detail": f"Asset '{aid}' URI is not a file:// URI: {uri}"})
        findings.extend(lint_untrusted_text(uri, source=f"asset.{aid}.uri") + scan_secrets_pii(uri, source=f"asset.{aid}.uri"))

    def asset_max_frames(a: dict[str, Any], kind: str) -> Fraction | None:
        # Support both video duration_frames AND audio-only duration_samples!
        if kind == "audio" and a.get("duration_samples") is not None:
            return Fraction(int(a["duration_samples"]), sr) * fps
        if a.get("duration_frames") is not None:
            return Fraction(int(a["duration_frames"]), 1)
        if a.get("duration_samples") is not None:
            return Fraction(int(a["duration_samples"]), sr) * fps
        return None

    def parse_speed(item: dict[str, Any]) -> Fraction | None:
        sp = item.get("speed")
        if sp is None:
            return Fraction(1, 1)
        if isinstance(sp, dict):
            n, d = sp.get("num"), sp.get("den")
            if isinstance(n, bool) or isinstance(d, bool) or not isinstance(n, int) or not isinstance(d, int) or n <= 0 or d <= 0:
                findings.append({"code": "PLAN_BAD_SPEED", "severity": "blocker", "detail": f"Item '{item.get('id')}' invalid rational speed {sp}"})
                return None
            return Fraction(n, d)
        if isinstance(sp, bool) or not isinstance(sp, (int, float)) or not math.isfinite(float(sp)) or float(sp) <= 0.0:
            findings.append({"code": "PLAN_BAD_SPEED", "severity": "blocker", "detail": f"Item '{item.get('id')}' speed must be a positive rational or number, got {sp!r}"})
            return None
        findings.append({"code": "PLAN_FLOAT_SPEED", "severity": "medium", "detail": f"Item '{item.get('id')}' should encode speed as {{num, den}}"})
        try:
            return Fraction(str(sp)).limit_denominator(10000)
        except (ValueError, ZeroDivisionError):
            findings.append({"code": "PLAN_BAD_SPEED", "severity": "blocker", "detail": f"Item '{item.get('id')}' unparseable speed {sp!r}"})
            return None

    seen_ids: set[str] = set()
    link_groups: dict[str, list[tuple[str, tuple[Fraction, Fraction], int]]] = {}
    max_timeline_end = 0
    seq_overlap_mode = str(seq.get("overlap_mode") or "otio_handle").strip().lower()

    for track in data.get("tracks") or []:
        tid = track.get("id", "unknown")
        for tk in ("id", "name", "notes"):
            if track.get(tk):
                tval = str(track[tk])
                findings.extend(lint_untrusted_text(tval, source=f"track.{tid}.{tk}") + scan_secrets_pii(tval, source=f"track.{tid}.{tk}"))
        kind = track.get("kind", "video")
        role = track.get("role", "")
        items = track.get("items") or []
        cursor = 0

        for idx, it in enumerate(items):
            if not isinstance(it, dict):
                findings.append({"code": "PLAN_BAD_ITEM", "severity": "blocker", "detail": f"Track '{tid}' item {idx} is not an object"})
                continue
            iid = it.get("id")
            for ik in ("id", "name", "label", "notes"):
                if it.get(ik):
                    ival = str(it[ik])
                    findings.extend(lint_untrusted_text(ival, source=f"item.{iid or idx}.{ik}") + scan_secrets_pii(ival, source=f"item.{iid or idx}.{ik}"))
            if iid:
                if iid in seen_ids:
                    findings.append({"code": "PLAN_DUPLICATE_ITEM_ID", "severity": "blocker", "detail": f"Duplicate item id '{iid}'"})
                seen_ids.add(iid)
            itype = it.get("type")

            if itype == "clip":
                aid = it.get("asset_id")
                a = assets.get(aid)
                if not a:
                    findings.append({"code": "PLAN_MISSING_ASSET_REF", "severity": "blocker", "detail": f"Clip '{iid}' references unknown asset '{aid}'"})
                    continue
                t_start = it.get("timeline_start_frames")
                dur = it.get("duration_frames")
                src_in = it.get("source_in_frames", 0)
                if not _is_int(t_start) or t_start < 0 or not _is_int(dur) or dur <= 0 or not _is_int(src_in) or src_in < 0:
                    findings.append({"code": "PLAN_BAD_CLIP_FRAMES", "severity": "blocker", "detail": f"Clip '{iid}' has invalid integer frame bounds"})
                    continue
                sp = parse_speed(it)
                if sp is None:
                    continue
                if role == "primary_spine" and t_start != cursor:
                    findings.append({"code": "PLAN_SPINE_GAP_OR_OVERLAP", "severity": "blocker", "detail": f"Primary spine '{tid}' clip '{iid}' starts at {t_start}, expected contiguous {cursor}"})
                elif role != "primary_spine" and t_start < cursor:
                    findings.append({"code": "PLAN_TRACK_OVERLAP", "severity": "blocker", "detail": f"Track '{tid}' clip '{iid}' starts at {t_start} before previous end {cursor}"})
                cursor = t_start + dur
                max_timeline_end = max(max_timeline_end, cursor)

                max_f = asset_max_frames(a, kind)
                if max_f is not None:
                    needed = Fraction(src_in, 1) + Fraction(dur, 1) * sp
                    if needed > max_f + Fraction(1, 1000):
                        findings.append({
                            "code": "PLAN_SRC_OVERFLOW",
                            "severity": "blocker",
                            "detail": f"Clip '{iid}' needs {float(needed):.2f} source frames (speed={sp}) > asset '{aid}' length {float(max_f):.2f}",
                        })

                gain_db = it.get("gain_db")
                if gain_db is not None and (isinstance(gain_db, bool) or not isinstance(gain_db, (int, float)) or not math.isfinite(gain_db) or gain_db < -96.0 or gain_db > 12.0):
                    findings.append({"code": "PLAN_BAD_GAIN_DB", "severity": "high", "detail": f"Clip '{iid}' gain_db={gain_db} out of [-96, +12] dB"})

                lg = it.get("link_group_id")
                if lg:
                    # Speed-aware J/L-cut sync invariant: BOTH speed and (source_in - timeline_start * speed) must match across linked tracks
                    link_groups.setdefault(lg, []).append((tid, (sp, Fraction(src_in, 1) - Fraction(t_start, 1) * sp), int(dur)))

            elif itype == "gap":
                dur = it.get("duration_frames")
                t_start = it.get("timeline_start_frames", cursor)
                if not _is_int(dur) or dur <= 0 or not _is_int(t_start) or t_start < 0:
                    findings.append({"code": "PLAN_BAD_GAP", "severity": "blocker", "detail": f"Gap '{iid}' timeline_start_frames/duration_frames must be valid ints"})
                    continue
                if role == "primary_spine" and t_start != cursor:
                    findings.append({"code": "PLAN_SPINE_GAP_OR_OVERLAP", "severity": "blocker", "detail": f"Primary spine '{tid}' gap '{iid}' starts at {t_start}, expected contiguous {cursor}"})
                elif role != "primary_spine" and t_start < cursor:
                    findings.append({"code": "PLAN_TRACK_OVERLAP", "severity": "blocker", "detail": f"Track '{tid}' gap '{iid}' starts at {t_start} before previous end {cursor}"})
                cursor = t_start + dur
                max_timeline_end = max(max_timeline_end, cursor)

            elif itype == "transition":
                tr_mode = str(it.get("overlap_mode") or seq_overlap_mode).strip().lower()
                consumes = bool(it.get("consumes_duration")) or tr_mode == "ffmpeg_xfade"
                prev_clip = next((items[j] for j in range(idx - 1, -1, -1) if isinstance(items[j], dict) and items[j].get("type") == "clip"), None)
                next_clip = next((items[j] for j in range(idx + 1, len(items)) if isinstance(items[j], dict) and items[j].get("type") == "clip"), None)
                if consumes:
                    raw_dur = it.get("duration_frames")
                    raw_in = it.get("in_offset_frames", 0)
                    raw_out = it.get("out_offset_frames", 0)
                    if raw_dur is not None:
                        if not _is_int(raw_dur) or raw_dur <= 0:
                            findings.append({"code": "PLAN_BAD_TRANSITION_OFFSETS", "severity": "blocker", "detail": f"Transition '{iid}' duration_frames must be positive integer, got {raw_dur!r}"})
                            continue
                        ov = raw_dur
                    else:
                        if not _is_int(raw_in) or not _is_int(raw_out) or raw_in < 0 or raw_out < 0 or (raw_in + raw_out) <= 0:
                            findings.append({"code": "PLAN_BAD_TRANSITION_OFFSETS", "severity": "blocker", "detail": f"Transition '{iid}' xfade requires positive duration_frames or offsets ({raw_in}, {raw_out})"})
                            continue
                        ov = raw_in + raw_out
                    if prev_clip and _is_int(prev_clip.get("duration_frames")) and ov > prev_clip["duration_frames"]:
                        findings.append({"code": "PLAN_TRANSITION_EXCEEDS_CLIP", "severity": "blocker", "detail": f"Transition '{iid}' overlap={ov} exceeds previous clip '{prev_clip.get('id')}' duration {prev_clip['duration_frames']}"})
                    if next_clip and _is_int(next_clip.get("duration_frames")) and ov > next_clip["duration_frames"]:
                        findings.append({"code": "PLAN_TRANSITION_EXCEEDS_CLIP", "severity": "blocker", "detail": f"Transition '{iid}' overlap={ov} exceeds next clip '{next_clip.get('id')}' duration {next_clip['duration_frames']}"})
                    continue

                # Standard OTIO handle-borrowing semantics: in_offset extends PREVIOUS clip's tail; out_offset extends NEXT clip's head!
                raw_in = it.get("in_offset_frames", 0)
                raw_out = it.get("out_offset_frames", 0)
                if not _is_int(raw_in) or not _is_int(raw_out):
                    findings.append({"code": "PLAN_BAD_TRANSITION_OFFSETS", "severity": "blocker", "detail": f"Transition '{iid}' offsets must be integers"})
                    continue
                in_off, out_off = raw_in, raw_out
                if in_off < 0 or out_off < 0 or (in_off == 0 and out_off == 0):
                    findings.append({"code": "PLAN_BAD_TRANSITION_OFFSETS", "severity": "blocker", "detail": f"Transition '{iid}' has invalid offsets ({in_off}, {out_off})"})
                    continue
                if prev_clip and in_off > 0:
                    p_dur = prev_clip.get("duration_frames")
                    p_sin = prev_clip.get("source_in_frames", 0)
                    pa = assets.get(prev_clip.get("asset_id"))
                    psp = parse_speed(prev_clip) or Fraction(1, 1)
                    if _is_int(p_dur) and in_off > p_dur:
                        findings.append({
                            "code": "PLAN_TRANSITION_EXCEEDS_CLIP",
                            "severity": "blocker",
                            "detail": f"Transition '{iid}' in_offset={in_off} exceeds previous clip '{prev_clip.get('id')}' duration {p_dur}",
                        })
                    if pa and _is_int(p_dur) and _is_int(p_sin):
                        pmax = asset_max_frames(pa, kind)
                        pneed = Fraction(p_sin, 1) + Fraction(p_dur + in_off, 1) * psp
                        if pmax is not None and pneed > pmax + Fraction(1, 1000):
                            findings.append({
                                "code": "PLAN_TRANSITION_TAIL_HANDLE_OVERFLOW",
                                "severity": "blocker",
                                "detail": f"Transition '{iid}' in_offset={in_off} overflows previous clip '{prev_clip.get('id')}' tail handle ({float(pneed):.2f} > {float(pmax):.2f})",
                            })
                if next_clip and out_off > 0:
                    n_dur = next_clip.get("duration_frames")
                    n_sin = next_clip.get("source_in_frames", 0)
                    if _is_int(n_dur) and out_off > n_dur:
                        findings.append({
                            "code": "PLAN_TRANSITION_EXCEEDS_CLIP",
                            "severity": "blocker",
                            "detail": f"Transition '{iid}' out_offset={out_off} exceeds next clip '{next_clip.get('id')}' duration {n_dur}",
                        })
                    if _is_int(n_sin):
                        nsp = parse_speed(next_clip) or Fraction(1, 1)
                        nhead = Fraction(n_sin, 1) - Fraction(out_off, 1) * nsp
                        if nhead < 0:
                            findings.append({
                                "code": "PLAN_TRANSITION_HEAD_HANDLE_OVERFLOW",
                                "severity": "blocker",
                                "detail": f"Transition '{iid}' out_offset={out_off} underflows next clip '{next_clip.get('id')}' head handle (source_in={n_sin})",
                            })

    # Speed-aware J/L-cut link_group_id sync invariant
    for lg, members in link_groups.items():
        sigs = {m[1] for m in members}
        if len(sigs) > 1:
            findings.append({
                "code": "PLAN_LINK_GROUP_DESYNC",
                "severity": "blocker",
                "detail": f"link_group_id '{lg}' clips have mismatched (speed, source_in - timeline_start*speed): {[(str(s), str(o)) for s, o in sorted(sigs)]}",
            })

    # Captions & markers bounds
    prev_cap_end = -1
    for cap in data.get("captions") or []:
        sf, ef = cap.get("start_frames"), cap.get("end_frames")
        txt = str(cap.get("text") or "")
        findings.extend(lint_untrusted_text(txt, source=f"caption.{cap.get('id')}") + scan_secrets_pii(txt, source=f"caption.{cap.get('id')}"))
        if not _is_int(sf) or not _is_int(ef) or ef <= sf:
            findings.append({"code": "PLAN_BAD_CAPTION_BOUNDS", "severity": "blocker", "detail": f"Caption '{cap.get('id')}' has invalid bounds {sf}..{ef}"})
        elif sf < prev_cap_end:
            findings.append({"code": "PLAN_CAPTION_OVERLAP", "severity": "blocker", "detail": f"Caption '{cap.get('id')}' overlaps previous caption"})
        if _is_int(ef):
            prev_cap_end = max(prev_cap_end, ef)
            if max_timeline_end > 0 and ef > max_timeline_end:
                findings.append({"code": "PLAN_CAPTION_EOF_OVERRUN", "severity": "blocker", "detail": f"Caption '{cap.get('id')}' ends at {ef} > timeline end {max_timeline_end}"})

    for mk in data.get("markers") or []:
        fr = mk.get("frame")
        findings.extend(lint_untrusted_text(str(mk.get("label") or ""), source=f"marker.{mk.get('id')}") + scan_secrets_pii(str(mk.get("label") or ""), source=f"marker.{mk.get('id')}"))
        if not _is_int(fr) or fr < 0 or (max_timeline_end > 0 and fr > max_timeline_end):
            findings.append({"code": "PLAN_MARKER_OUT_OF_BOUNDS", "severity": "high", "detail": f"Marker '{mk.get('id')}' frame {fr} outside 0..{max_timeline_end}"})


def _safe_parse_xml(raw_text: str, findings: list[dict[str, Any]], label: str) -> ET.Element | None:
    if _UNSAFE_XML_DTD_RE.search(raw_text):
        findings.append({"code": "XML_UNSAFE_DTD_OR_ENTITY", "severity": "blocker", "detail": f"{label} contains forbidden XML ENTITY or SYSTEM/PUBLIC/subset DTD (XXE/XEE risk)"})
        return None
    cleaned = _BARE_FCP_DOCTYPE_RE.sub("", raw_text)
    pre_hits = lint_untrusted_text(cleaned, source=label) + scan_secrets_pii(cleaned, source=label)
    findings.extend(pre_hits)
    seen_codes = {h["code"] for h in pre_hits}
    try:
        root = ET.fromstring(cleaned)
    except ET.ParseError as exc:
        findings.append({"code": "XML_PARSE_ERROR", "severity": "blocker", "detail": f"{label} parse error: {exc}"})
        return None
    # Re-scan decoded XML element text/tail/attributes to defeat numeric character reference obfuscation (&#x69;gnore...)
    decoded_chunks: list[str] = []
    for elem in root.iter():
        if elem.text:
            decoded_chunks.append(elem.text)
        if elem.tail:
            decoded_chunks.append(elem.tail)
        for av in elem.attrib.values():
            if av:
                decoded_chunks.append(av)
    if decoded_chunks:
        decoded_blob = "\n".join(decoded_chunks)
        for hit in lint_untrusted_text(decoded_blob, source=f"{label}.decoded") + scan_secrets_pii(decoded_blob, source=f"{label}.decoded"):
            if hit["code"] not in seen_codes:
                findings.append(hit)
                seen_codes.add(hit["code"])
    return root


def _validate_fcpxml(raw_text: str, findings: list[dict[str, Any]]) -> None:
    root = _safe_parse_xml(raw_text, findings, "fcpxml")
    if root is None:
        return
    if root.tag != "fcpxml":
        findings.append({"code": "FCPXML_BAD_ROOT", "severity": "blocker", "detail": f"Expected <fcpxml> root, got <{root.tag}>"})
        return

    formats: dict[str, Fraction] = {}
    assets: dict[str, dict[str, Any]] = {}
    seen_res: set[str] = set()
    for res in root.findall("./resources/*"):
        rid = res.attrib.get("id", "")
        if not rid:
            findings.append({"code": "FCPXML_EMPTY_RESOURCE_ID", "severity": "blocker", "detail": f"<{res.tag}> missing id"})
            continue
        if rid in seen_res:
            findings.append({"code": "FCPXML_DUPLICATE_RESOURCE_ID", "severity": "blocker", "detail": f"Duplicate resource id '{rid}'"})
        seen_res.add(rid)
        if res.tag == "format" and res.attrib.get("frameDuration"):
            try:
                fd_val = _parse_fcpxml_time(res.attrib["frameDuration"])
                if fd_val <= 0:
                    findings.append({"code": "FCPXML_BAD_FRAME_DURATION", "severity": "blocker", "detail": f"frameDuration must be positive, got {res.attrib['frameDuration']!r}"})
                else:
                    formats[rid] = fd_val
            except ValueError as exc:
                findings.append({"code": "FCPXML_BAD_FRAME_DURATION", "severity": "blocker", "detail": str(exc)})
        elif res.tag == "asset":
            try:
                st = _parse_fcpxml_time(res.attrib.get("start", "0s"))
                du = _parse_fcpxml_time(res.attrib.get("duration", "0s"))
                assets[rid] = {"start": st, "duration": du}
            except ValueError as exc:
                findings.append({"code": "FCPXML_BAD_ASSET_TIME", "severity": "blocker", "detail": str(exc)})

    for seq in root.findall(".//sequence"):
        fmt_id = seq.attrib.get("format", "")
        fd = formats.get(fmt_id)
        if fd is None:
            findings.append({"code": "FCPXML_UNKNOWN_FORMAT_REF", "severity": "blocker", "detail": f"<sequence> references unknown format '{fmt_id}'"})
            continue
        for attr in ("tcStart", "duration"):
            if attr in seq.attrib:
                try:
                    t = _parse_fcpxml_time(seq.attrib[attr])
                    if (t / fd).denominator != 1:
                        findings.append({
                            "code": "FCPXML_OFF_GRID_TIME",
                            "severity": "blocker",
                            "detail": f"<sequence {attr}={seq.attrib[attr]!r}> is NOT an exact integer multiple of frameDuration {fd}s",
                        })
                except ValueError as exc:
                    findings.append({"code": "FCPXML_BAD_TIME", "severity": "blocker", "detail": str(exc)})

        # Check <spine> contiguity, overlaps, and <gap> grid alignment
        for spine in seq.findall("./spine"):
            prev_end: Fraction | None = None
            for child in list(spine):
                if child.tag in ("asset-clip", "clip", "gap", "ref-clip", "mc-clip", "sync-clip"):
                    if "offset" in child.attrib and "duration" in child.attrib:
                        try:
                            co = _parse_fcpxml_time(child.attrib["offset"])
                            cd = _parse_fcpxml_time(child.attrib["duration"])
                            if child.tag == "gap":
                                if cd <= 0:
                                    findings.append({"code": "FCPXML_NON_POSITIVE_DURATION", "severity": "blocker", "detail": f"<gap> duration must be > 0, got {child.attrib['duration']!r}"})
                                if (co / fd).denominator != 1 or (cd / fd).denominator != 1:
                                    findings.append({"code": "FCPXML_OFF_GRID_TIME", "severity": "blocker", "detail": f"<gap offset={child.attrib['offset']!r} duration={child.attrib['duration']!r}> is off-grid for frameDuration {fd}s"})
                            if prev_end is not None and co < prev_end:
                                findings.append({
                                    "code": "FCPXML_SPINE_OVERLAP",
                                    "severity": "blocker",
                                    "detail": f"Spine <{child.tag}> offset {co}s overlaps previous spine item ending at {prev_end}s",
                                })
                            prev_end = co + cd
                        except ValueError as exc:
                            if child.tag == "gap":
                                findings.append({"code": "FCPXML_BAD_TIME", "severity": "blocker", "detail": str(exc)})

        for clip in seq.findall(".//asset-clip"):
            ref = clip.attrib.get("ref", "")
            if not ref or ref not in assets:
                findings.append({"code": "FCPXML_BAD_ASSET_REF", "severity": "blocker", "detail": f"<asset-clip> invalid ref='{ref}'"})
            # Check strict DTD child order: adjust-transform MUST precede adjust-blend
            child_tags = [c.tag for c in list(clip)]
            if "adjust-blend" in child_tags and "adjust-transform" in child_tags:
                if child_tags.index("adjust-blend") < child_tags.index("adjust-transform"):
                    findings.append({"code": "FCPXML_DTD_CHILD_ORDER", "severity": "blocker", "detail": "<adjust-blend> appears before <adjust-transform> (rejected by Apple FCPXML DTD)"})
            for attr in ("offset", "duration", "start"):
                if attr in clip.attrib:
                    try:
                        t = _parse_fcpxml_time(clip.attrib[attr])
                        if attr in ("offset", "duration") and (t / fd).denominator != 1:
                            findings.append({
                                "code": "FCPXML_OFF_GRID_TIME",
                                "severity": "blocker",
                                "detail": f"<asset-clip name={clip.attrib.get('name')!r} {attr}={clip.attrib[attr]!r}> is off-grid for frameDuration {fd}s",
                            })
                    except ValueError as exc:
                        findings.append({"code": "FCPXML_BAD_TIME", "severity": "blocker", "detail": str(exc)})

            # Non-positive duration & TimeMap-aware bounds check (Clean Trap requires >=2 valid <timept> nodes!)
            if "duration" in clip.attrib:
                try:
                    c_dur = _parse_fcpxml_time(clip.attrib["duration"])
                    if c_dur <= 0:
                        findings.append({"code": "FCPXML_NON_POSITIVE_DURATION", "severity": "blocker", "detail": f"<asset-clip name={clip.attrib.get('name')!r}> duration must be > 0, got {clip.attrib['duration']!r}"})
                    elif ref in assets:
                        c_start = _parse_fcpxml_time(clip.attrib.get("start", "0s"))
                        a_info = assets[ref]
                        if c_start < a_info["start"]:
                            findings.append({
                                "code": "FCPXML_ASSET_START_UNDERFLOW",
                                "severity": "blocker",
                                "detail": f"<asset-clip ref='{ref}'> start {c_start}s precedes source asset start {a_info['start']}s",
                            })
                        tmap = clip.find("timeMap")
                        valid_timemap = False
                        if tmap is not None:
                            tpts = tmap.findall("timept")
                            parsed_vals: list[Fraction] = []
                            for tp in tpts:
                                if "time" in tp.attrib and "value" in tp.attrib:
                                    try:
                                        _parse_fcpxml_time(tp.attrib["time"])
                                        parsed_vals.append(_parse_fcpxml_time(tp.attrib["value"]))
                                    except ValueError:
                                        pass
                            if len(parsed_vals) >= 2:
                                asset_end = a_info["start"] + a_info["duration"]
                                if a_info["duration"] <= 0 or (min(parsed_vals) >= a_info["start"] and max(parsed_vals) <= asset_end):
                                    valid_timemap = True
                        if not valid_timemap and a_info["duration"] > 0 and (c_start + c_dur) > (a_info["start"] + a_info["duration"]):
                            findings.append({
                                "code": "FCPXML_ASSET_BOUNDS_OVERFLOW",
                                "severity": "blocker",
                                "detail": f"<asset-clip ref='{ref}'> exceeds source asset bounds ({c_start + c_dur}s > {a_info['start'] + a_info['duration']}s)",
                            })
                except ValueError:
                    pass


def _validate_xmeml(raw_text: str, findings: list[dict[str, Any]]) -> None:
    root = _safe_parse_xml(raw_text, findings, "xmeml")
    if root is None:
        return
    # Check double-encoded %2526 pathurl trap & MP3 audio drift risk
    for pu in root.findall(".//pathurl"):
        val = (pu.text or "").strip()
        if "%2526" in val:
            findings.append({"code": "XMEML_DOUBLE_ENCODED_AMP", "severity": "blocker", "detail": f"Double-encoded '%2526' in <pathurl> causes Media Offline in Premiere: {val}"})
        if re.match(r"^file://localhost/[A-Za-z]:/", val):
            findings.append({"code": "XMEML_UNENCODED_WIN_COLON", "severity": "high", "detail": f"Encode Windows drive colon as %3a in Premiere <pathurl>: {val}"})
        if val.lower().endswith(".mp3"):
            findings.append({"code": "XMEML_MP3_AUDIO_DRIFT_RISK", "severity": "high", "detail": f"MP3 media in Premiere XMEML causes frame-seek/VBR drift; conform to 48 kHz WAV: {val}"})

    # Check sequence <rate> missing <ntsc> tag
    for rate in root.findall(".//sequence/rate"):
        tb = (rate.findtext("timebase") or "").strip()
        ntsc = rate.find("ntsc")
        if tb in ("24", "30", "60") and ntsc is None:
            findings.append({"code": "XMEML_MISSING_NTSC_TAG", "severity": "medium", "detail": f"XMEML <sequence><rate> timebase={tb} omits explicit <ntsc>TRUE/FALSE</ntsc> tag"})

    # Check linear audio gain vs accidental dB input (normalize whitespace/hyphens in effectid)
    for eff in root.findall(".//effect"):
        eid = re.sub(r"[\s_-]+", "", (eff.findtext("effectid") or "").lower())
        if "audiolevels" in eid:
            for val_el in eff.findall(".//parameter[parameterid='level']/value"):
                try:
                    v = float(val_el.text or "1")
                    if v < 0.0:
                        findings.append({
                            "code": "XMEML_DB_PASSED_AS_LINEAR_GAIN",
                            "severity": "blocker",
                            "detail": f"XMEML audiolevels expects linear amplitude 10^(dB/20) >= 0, got negative value {v} (likely raw dB!)",
                        })
                    elif v > 4.0:
                        findings.append({"code": "XMEML_EXCESSIVE_LINEAR_GAIN", "severity": "high", "detail": f"XMEML linear audio gain {v} exceeds +12 dB (3.981)"})
                except ValueError:
                    pass

    # Check clipitem bounds, track overlaps, and transition abutting clipitem -1 edge sentinel
    for track in root.findall(".//track"):
        children = list(track)
        prev_clip_end: int | None = None
        for i, el in enumerate(children):
            if el.tag == "clipitem":
                st_txt = (el.findtext("start") or "").strip()
                en_txt = (el.findtext("end") or "").strip()
                if st_txt and en_txt:
                    try:
                        st_v, en_v = int(st_txt), int(en_txt)
                        if st_v < -1 or en_v < -1:
                            findings.append({"code": "XMEML_BAD_CLIP_BOUNDS", "severity": "blocker", "detail": f"XMEML <clipitem> negative frame bound start={st_v}, end={en_v}"})
                        elif st_v != -1 and en_v != -1:
                            if en_v <= st_v:
                                findings.append({"code": "XMEML_BAD_CLIP_BOUNDS", "severity": "blocker", "detail": f"XMEML <clipitem> has invalid bounds start={st_v}, end={en_v}"})
                            else:
                                if prev_clip_end is not None and st_v < prev_clip_end:
                                    findings.append({"code": "XMEML_TRACK_OVERLAP", "severity": "blocker", "detail": f"XMEML <clipitem> start={st_v} overlaps previous clip end={prev_clip_end}"})
                                prev_clip_end = en_v
                        else:
                            if st_v != -1 and prev_clip_end is not None and st_v < prev_clip_end:
                                findings.append({"code": "XMEML_TRACK_OVERLAP", "severity": "blocker", "detail": f"XMEML <clipitem> start={st_v} overlaps previous clip end={prev_clip_end}"})
                            if en_v != -1 and en_v > 0:
                                prev_clip_end = max(prev_clip_end or 0, en_v)
                    except ValueError:
                        findings.append({"code": "XMEML_BAD_CLIP_BOUNDS", "severity": "blocker", "detail": f"XMEML <clipitem> non-integer start={st_txt!r}/end={en_txt!r}"})
            elif el.tag == "transitionitem":
                if i > 0 and children[i - 1].tag == "clipitem":
                    end_txt = (children[i - 1].findtext("end") or "").strip()
                    if end_txt != "-1":
                        findings.append({
                            "code": "XMEML_TRANSITION_MISSING_END_SENTINEL",
                            "severity": "blocker",
                            "detail": f"Clip before <transitionitem> must set <end>-1</end>, got {end_txt!r}",
                        })
                if i + 1 < len(children) and children[i + 1].tag == "clipitem":
                    start_txt = (children[i + 1].findtext("start") or "").strip()
                    if start_txt != "-1":
                        findings.append({
                            "code": "XMEML_TRANSITION_MISSING_START_SENTINEL",
                            "severity": "blocker",
                            "detail": f"Clip after <transitionitem> must set <start>-1</start>, got {start_txt!r}",
                        })


def _validate_capcut(data: dict[str, Any], findings: list[dict[str, Any]]) -> None:
    """Validate CapCut draft_content.json microsecond segment bounds, overlaps, and untrusted text/secrets."""
    seen_sec: set[str] = set()

    def scan_strings(node: Any, depth: int = 0) -> None:
        if depth > 25:
            return
        if isinstance(node, str):
            for hit in lint_untrusted_text(node, source="capcut") + scan_secrets_pii(node, source="capcut"):
                if hit["code"] not in seen_sec:
                    findings.append(hit)
                    seen_sec.add(hit["code"])
        elif isinstance(node, dict):
            for v in node.values():
                scan_strings(v, depth + 1)
        elif isinstance(node, list):
            for v in node:
                scan_strings(v, depth + 1)

    scan_strings(data)
    for ti, tr in enumerate(data.get("tracks") or []):
        if not isinstance(tr, dict):
            continue
        segs = tr.get("segments") or []
        valid_ranges: list[tuple[int, int, int]] = []
        for si, seg in enumerate(segs):
            if not isinstance(seg, dict):
                continue
            trange = seg.get("target_timerange")
            if not isinstance(trange, dict):
                findings.append({"code": "CAPCUT_BAD_TIMERANGE", "severity": "blocker", "detail": f"CapCut track {ti} segment {si} target_timerange must be an object, got {type(trange).__name__}"})
                continue
            st = trange.get("start")
            du = trange.get("duration")
            if not _is_int(st) or not _is_int(du) or st < 0 or du <= 0:
                findings.append({"code": "CAPCUT_BAD_TIMERANGE", "severity": "blocker", "detail": f"CapCut track {ti} segment {si} has invalid microsecond target_timerange {trange!r}"})
                continue
            valid_ranges.append((st, du, si))
        valid_ranges.sort(key=lambda item: (item[0], item[1]))
        prev_end = 0
        for st, du, si in valid_ranges:
            if st < prev_end:
                findings.append({"code": "CAPCUT_SEGMENT_OVERLAP", "severity": "blocker", "detail": f"CapCut track {ti} segment {si} start={st}us overlaps previous end={prev_end}us"})
            prev_end = max(prev_end, st + du)


def _validate_otio(data: dict[str, Any], findings: list[dict[str, Any]]) -> None:
    if not str(data.get("OTIO_SCHEMA", "")).startswith("Timeline."):
        findings.append({"code": "OTIO_BAD_ROOT_SCHEMA", "severity": "blocker", "detail": f"Expected Timeline.* OTIO_SCHEMA, got {data.get('OTIO_SCHEMA')!r}"})
        return

    seen_sec: set[str] = set()

    def walk(node: Any, depth: int = 0) -> None:
        if depth > 40:
            findings.append({"code": "OTIO_MAX_DEPTH", "severity": "blocker", "detail": "OTIO nesting exceeds safe depth 40"})
            return
        if isinstance(node, str):
            for hit in lint_untrusted_text(node, source="otio") + scan_secrets_pii(node, source="otio"):
                if hit["code"] not in seen_sec:
                    findings.append(hit)
                    seen_sec.add(hit["code"])
            return
        if isinstance(node, dict):
            schema = str(node.get("OTIO_SCHEMA", ""))
            if schema.startswith("MissingReference."):
                findings.append({"code": "OTIO_MISSING_REFERENCE", "severity": "blocker", "detail": "Timeline contains MissingReference"})
            if schema.startswith("RationalTime."):
                rate = node.get("rate")
                val = node.get("value")
                if not isinstance(rate, (int, float)) or rate <= 0 or not math.isfinite(rate) or not isinstance(val, (int, float)) or not math.isfinite(val):
                    findings.append({"code": "OTIO_BAD_RATIONAL_TIME", "severity": "blocker", "detail": f"Invalid RationalTime: {node}"})
            if schema.startswith("Clip."):
                sr = node.get("source_range") or {}
                dur = (sr.get("duration") or {}).get("value")
                if isinstance(dur, (int, float)) and dur <= 0:
                    findings.append({"code": "OTIO_NON_POSITIVE_CLIP", "severity": "blocker", "detail": f"Clip '{node.get('name')}' has non-positive duration {dur}"})
                amrk = node.get("active_media_reference_key")
                mrefs = node.get("media_references")
                if amrk and isinstance(mrefs, dict) and amrk not in mrefs:
                    findings.append({"code": "OTIO_BAD_ACTIVE_MEDIA_KEY", "severity": "blocker", "detail": f"Clip '{node.get('name')}' active_media_reference_key '{amrk}' missing"})
            for v in node.values():
                walk(v, depth + 1)
        elif isinstance(node, list):
            for item in node:
                walk(item, depth + 1)

    walk(data)


def run_plan_check(path: str, expected_sha256: str | None = None) -> dict[str, Any]:
    """Validate edit_plan.json, FCPXML (.fcpxml/.fcpxmld), XMEML (.xml), OTIO (.otio/.otioz), or CapCut draft JSON."""
    findings: list[dict[str, Any]] = []
    if not os.path.exists(path):
        return {"status": "BLOCKED", "format": "missing", "findings": [{"code": "FILE_NOT_FOUND", "severity": "blocker", "detail": path}], "counts": {"blocker": 1, "high": 0, "medium": 0, "low": 0}}

    target = path
    if os.path.isdir(path) and os.path.exists(os.path.join(path, "Info.fcpxml")):
        target = os.path.join(path, "Info.fcpxml")
    elif os.path.isdir(path) and os.path.exists(os.path.join(path, "content.otio")):
        target = os.path.join(path, "content.otio")
    if not os.path.isfile(target):
        return {"status": "BLOCKED", "format": "directory", "findings": [{"code": "NOT_A_FILE", "severity": "blocker", "detail": f"Expected a timeline file or .fcpxmld/.otiod bundle: {path}"}], "counts": {"blocker": 1, "high": 0, "medium": 0, "low": 0}}

    actual_sha = sha256_file(target)
    if expected_sha256 and actual_sha.lower() != expected_sha256.strip().lower():
        findings.append({
            "code": "PLAN_SHA256_MISMATCH",
            "severity": "blocker",
            "detail": f"Plan file SHA-256 {actual_sha} does not match expected_plan_sha256 {expected_sha256} (refusing silent overwrite of human edits)",
        })

    ext = os.path.splitext(target)[1].lower()
    fmt = "unknown"

    if ext == ".otioz":
        fmt = "otioz"
        try:
            with zipfile.ZipFile(target, "r") as zf:
                zi = zf.getinfo("content.otio")
                if zi.file_size > MAX_OTIOZ_BYTES:
                    findings.append({"code": "OTIOZ_SIZE_EXCEEDED", "severity": "blocker", "detail": f"content.otio exceeds {MAX_OTIOZ_BYTES} byte cap ({zi.file_size} bytes)"})
                    raw_bytes = b""
                else:
                    with zf.open(zi, "r") as zfh:
                        raw_bytes = zfh.read(MAX_OTIOZ_BYTES + 1)
                    if len(raw_bytes) > MAX_OTIOZ_BYTES:
                        findings.append({"code": "OTIOZ_SIZE_EXCEEDED", "severity": "blocker", "detail": f"content.otio decompressed stream exceeds {MAX_OTIOZ_BYTES} byte cap"})
                        raw_bytes = b""
            if raw_bytes:
                parsed_otio = json.loads(raw_bytes.decode("utf-8"))
                if isinstance(parsed_otio, dict):
                    _validate_otio(parsed_otio, findings)
                else:
                    findings.append({"code": "OTIO_BAD_ROOT_SCHEMA", "severity": "blocker", "detail": "content.otio root must be a JSON object"})
        except Exception as exc:
            findings.append({"code": "OTIOZ_READ_ERROR", "severity": "blocker", "detail": str(exc)})
    elif ext in (".fcpxml", ".xml"):
        with open(target, "r", encoding="utf-8", errors="replace") as fh:
            raw_text = fh.read()
        if "<fcpxml" in raw_text:
            fmt = "fcpxml"
            _validate_fcpxml(raw_text, findings)
        elif "<xmeml" in raw_text:
            fmt = "xmeml"
            _validate_xmeml(raw_text, findings)
        else:
            findings.append({"code": "UNKNOWN_XML_FORMAT", "severity": "blocker", "detail": "XML file is neither <fcpxml> nor <xmeml>"})
    else:
        with open(target, "r", encoding="utf-8", errors="replace") as fh:
            raw_text = fh.read()
        try:
            data = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            findings.append({"code": "JSON_PARSE_ERROR", "severity": "blocker", "detail": str(exc)})
            data = None
        if data is not None:
            if isinstance(data, dict):
                if str(data.get("OTIO_SCHEMA", "")).startswith("Timeline."):
                    fmt = "otio"
                    _validate_otio(data, findings)
                elif str(data.get("schema", "")).startswith("video_edit_plan/"):
                    fmt = "video_edit_plan"
                    _validate_edit_plan(data, findings)
                elif isinstance(data.get("tracks"), list) and ("materials" in data or "canvas_config" in data):
                    fmt = "capcut_draft"
                    _validate_capcut(data, findings)
                else:
                    findings.append({"code": "UNKNOWN_PLAN_JSON", "severity": "blocker", "detail": "JSON is not video_edit_plan/1.0, OTIO Timeline.1, or CapCut draft_content.json"})
            else:
                findings.append({"code": "UNKNOWN_PLAN_JSON", "severity": "blocker", "detail": f"Expected JSON object root, got {type(data).__name__}"})

    counts = {sev: sum(1 for f in findings if f["severity"] == sev) for sev in ("blocker", "high", "medium", "low")}
    return {
        "status": "BLOCKED" if counts["blocker"] > 0 else ("NEEDS_WORK" if counts["high"] > 0 else "OK"),
        "format": fmt,
        "sha256": actual_sha,
        "findings": findings,
        "counts": counts,
    }


def _fmt_yt_ts(seconds: float, use_hours: bool) -> str:
    sec = max(0, int(round(seconds)))
    if use_hours or sec >= 3600:
        h, rem = divmod(sec, 3600)
        m, s = divmod(rem, 60)
        return f"{h}:{m:02d}:{s:02d}"
    m, s = divmod(sec, 60)
    return f"{m:02d}:{s:02d}"


def run_chapters(path: str, max_bytes: int = 5000) -> dict[str, Any]:
    """Compile post-xfade YouTube chapters from edit_plan.json with explicit warnings (zero silent drops)."""
    if not os.path.isfile(path):
        return {"status": "BLOCKED", "findings": [{"code": "FILE_NOT_FOUND", "severity": "blocker", "detail": path}], "counts": {"blocker": 1, "high": 0, "medium": 0, "low": 0}}
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.loads(fh.read())
    except (OSError, json.JSONDecodeError) as exc:
        return {"status": "BLOCKED", "findings": [{"code": "JSON_PARSE_ERROR", "severity": "blocker", "detail": str(exc)}], "counts": {"blocker": 1, "high": 0, "medium": 0, "low": 0}}
    if not isinstance(data, dict):
        return {"status": "BLOCKED", "findings": [{"code": "UNKNOWN_PLAN_JSON", "severity": "blocker", "detail": "Expected JSON object root"}], "counts": {"blocker": 1, "high": 0, "medium": 0, "low": 0}}

    seq = data.get("sequence") or {}
    rn, rd = seq.get("rate_num", 30), seq.get("rate_den", 1)
    if not _is_int(rn) or not _is_int(rd) or rn <= 0 or rd <= 0:
        return {"status": "BLOCKED", "findings": [{"code": "PLAN_BAD_TIMEBASE", "severity": "blocker", "detail": f"Invalid sequence rate {rn}/{rd}"}], "counts": {"blocker": 1, "high": 0, "medium": 0, "low": 0}}
    fps = Fraction(rn, rd)
    seq_overlap_mode = str(seq.get("overlap_mode") or "otio_handle").strip().lower()

    # Compute total post-transition timeline duration on the FIRST primary video spine & collect FFmpeg xfade overlaps
    total_frames = 0
    xfade_overlaps: list[tuple[int, int]] = []  # (cut_frame, overlap_frames)
    for tr in data.get("tracks") or []:
        if isinstance(tr, dict) and tr.get("kind", "video") == "video" and (tr.get("role") == "primary_spine" or tr.get("id") == "V1"):
            spine_cursor = 0
            for it in tr.get("items") or []:
                if not isinstance(it, dict):
                    continue
                itype = it.get("type")
                if itype in ("clip", "gap"):
                    st_f = it.get("timeline_start_frames", spine_cursor)
                    du_f = it.get("duration_frames", 0)
                    if _is_int(st_f) and _is_int(du_f) and du_f > 0:
                        spine_cursor = st_f + du_f
                        total_frames = max(total_frames, spine_cursor)
                elif itype == "transition":
                    tr_mode = str(it.get("overlap_mode") or seq_overlap_mode).strip().lower()
                    consumes = bool(it.get("consumes_duration")) or tr_mode == "ffmpeg_xfade"
                    if consumes:
                        in_o = it.get("in_offset_frames", 0)
                        out_o = it.get("out_offset_frames", 0)
                        ov = it.get("duration_frames")
                        if _is_int(ov) and ov > 0:
                            ov_f = ov
                        elif _is_int(in_o) and _is_int(out_o):
                            ov_f = max(0, in_o + out_o)
                        else:
                            ov_f = 0
                        if ov_f > 0:
                            xfade_overlaps.append((spine_cursor, ov_f))
            break

    total_overlap_f = sum(ov for _, ov in xfade_overlaps)
    effective_total_frames = max(0, total_frames - total_overlap_f) if total_frames > 0 else 0
    total_s = float(Fraction(effective_total_frames, 1) / fps) if effective_total_frames > 0 else 0.0

    def _adjust_frame(raw_f: int) -> int:
        shift = sum(ov for cut_f, ov in xfade_overlaps if cut_f <= raw_f)
        return max(0, raw_f - shift)

    markers = [m for m in (data.get("markers") or []) if isinstance(m, dict) and m.get("kind", "chapter") == "chapter"]
    markers.sort(key=lambda m: int(m.get("frame", 0)) if _is_int(m.get("frame", 0)) else 0)

    findings: list[dict[str, Any]] = []
    max_marker_s = max(
        (float(Fraction(_adjust_frame(int(m.get("frame", 0))), 1) / fps) for m in markers if _is_int(m.get("frame", 0)) and int(m.get("frame", 0)) >= 0),
        default=0.0,
    )
    use_hours = max(total_s, round(max_marker_s)) >= 3600.0
    lines: list[str] = []
    chapter_times: list[float] = []

    for i, mk in enumerate(markers):
        raw_fr = mk.get("frame", 0)
        if not _is_int(raw_fr) or raw_fr < 0:
            findings.append({"code": "YT_CHAPTER_NEGATIVE_FRAME", "severity": "blocker", "detail": f"Chapter marker {i} has invalid frame {raw_fr!r}"})
            continue
        if total_frames > 0 and raw_fr > total_frames:
            findings.append({"code": "YT_CHAPTER_PAST_EOF", "severity": "blocker", "detail": f"Chapter marker {i} frame {raw_fr} exceeds timeline end {total_frames}"})
            continue
        adj_fr = _adjust_frame(raw_fr)
        t_s = float(Fraction(adj_fr, 1) / fps)
        label = str(mk.get("label") or "").strip()
        if not label:
            findings.append({"code": "YT_CHAPTER_EMPTY_LABEL", "severity": "blocker", "detail": f"Chapter marker {i} at frame {raw_fr} has empty label"})
            continue
        findings.extend(lint_untrusted_text(label, source=f"chapter.{i}") + scan_secrets_pii(label, source=f"chapter.{i}"))
        if "<" in label or ">" in label:
            findings.append({"code": "YT_CHAPTER_FORBIDDEN_ANGLE_BRACKET", "severity": "blocker", "detail": f"Chapter label contains forbidden '<' or '>': {label!r}"})
        if chapter_times and t_s - chapter_times[-1] < 10.0:
            findings.append({"code": "YT_CHAPTER_TOO_SHORT", "severity": "high", "detail": f"Chapter {len(chapter_times)} duration {t_s - chapter_times[-1]:.2f}s < 10.0s YouTube minimum"})
        chapter_times.append(t_s)
        lines.append(f"{_fmt_yt_ts(t_s, use_hours)} {label}")

    if len(chapter_times) < 3:
        findings.append({"code": "YT_CHAPTERS_MIN_3", "severity": "high", "detail": f"YouTube requires >= 3 valid chapters, found {len(chapter_times)}"})
    if chapter_times and round(chapter_times[0]) != 0:
        findings.append({"code": "YT_CHAPTER_MUST_START_ZERO", "severity": "blocker", "detail": f"First valid chapter starts at {chapter_times[0]:.2f}s (YouTube requires 00:00)"})

    if chapter_times and total_s > 0 and (total_s - chapter_times[-1]) < 10.0:
        findings.append({"code": "YT_FINAL_CHAPTER_TOO_SHORT", "severity": "high", "detail": f"Final chapter to EOF is {total_s - chapter_times[-1]:.2f}s (< 10.0s YouTube minimum)"})

    rendered = "\n".join(lines)
    byte_len = len(rendered.encode("utf-8"))
    if byte_len > max_bytes:
        findings.append({"code": "YT_DESCRIPTION_BYTE_LIMIT", "severity": "blocker", "detail": f"Chapter block is {byte_len} UTF-8 bytes (> {max_bytes})"})

    counts = {sev: sum(1 for f in findings if f["severity"] == sev) for sev in ("blocker", "high", "medium", "low")}
    return {
        "status": "BLOCKED" if counts["blocker"] > 0 else ("NEEDS_WORK" if counts["high"] > 0 else "OK"),
        "total_duration_s": round(total_s, 3),
        "xfade_overlap_frames": total_overlap_f,
        "chapter_count": len(lines),
        "utf8_bytes": byte_len,
        "chapters_text": rendered,
        "findings": findings,
        "counts": counts,
    }
