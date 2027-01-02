"""Zero-dependency SRT/WebVTT/ASS subtitle linter, WCAG contrast, safe-zone, and OpenType cmap checker."""

from __future__ import annotations

import bisect
import codecs
import math
import os
import re
import struct
import unicodedata
from fractions import Fraction
from typing import Any

from security_text import lint_untrusted_text, scan_secrets_pii

VALID_PROFILES = {
    "youtube-long", "vertical-short", "saas-demo", "motion-explainer",
    "vlog-montage", "paid-ad-ugc", "podcast-audio",
}

# Language readability ceilings: (max_cpl, max_lines, adult_cps, strict_cps, min_dur_s, max_dur_s, weighted_cjk)
LANG_PROFILES: dict[str, tuple[int, int, float, float, float, float, bool]] = {
    "en": (42, 2, 20.0, 17.0, 5.0 / 6.0, 7.0, False),
    "de": (42, 2, 17.0, 13.0, 5.0 / 6.0, 7.0, False),
    "pl": (42, 2, 17.0, 13.0, 5.0 / 6.0, 7.0, False),
    "he": (42, 2, 17.0, 13.0, 5.0 / 6.0, 7.0, False),
    "vi": (42, 2, 17.0, 13.0, 5.0 / 6.0, 7.0, False),
    "el": (42, 2, 17.0, 13.0, 5.0 / 6.0, 7.0, False),
    "sk": (42, 2, 17.0, 13.0, 5.0 / 6.0, 7.0, False),
    "ar": (42, 2, 20.0, 17.0, 5.0 / 6.0, 7.0, False),
    "hi": (42, 2, 22.0, 18.0, 5.0 / 6.0, 7.0, False),
    "ko": (16, 2, 12.0, 9.0, 5.0 / 6.0, 7.0, True),
    "zh": (16, 2, 9.0, 7.0, 5.0 / 6.0, 7.0, False),
    "ja": (13, 2, 4.0, 4.0, 0.5, 7.0, True),
}

KINSOKU_NO_START = set("。、，！？）」』】》ぁぃぅぇぉゃゅょっーァィゥェォャュョッ・：；々〕〉｝］")
KINSOKU_NO_END = set("（「『【《〔〈｛［")

# Safe zones normalized to reference dimensions: (x1, y1, x2, y2, ref_w, ref_h)
SAFE_ZONES: dict[str, tuple[int, int, int, int, int, int]] = {
    "social_ads_strict": (120, 288, 780, 1248, 1080, 1920),
    "social_organic": (90, 250, 900, 1410, 1080, 1920),
    "16x9_title_safe": (96, 54, 1824, 1026, 1920, 1080),
}

_SRT_TIME_RE = re.compile(r"(\d{2}):(\d{2}):(\d{2})([,.])(\d{3})")
_VTT_TIME_RE = re.compile(r"(?:(\d{2,}):)?(\d{2}):(\d{2})\.(\d{3})")
_ASS_TIME_RE = re.compile(r"(\d+):(\d{2}):(\d{2})\.(\d{2})")
_ASS_TAG_RE = re.compile(r"\{[^}]*\}")
# Strip only known SRT/WebVTT formatting and WebVTT intra-cue timestamp tags so math (`x < 10 and y > 2`) stays intact.
_KNOWN_SUB_TAG_RE = re.compile(r"</?(?:i|b|u|s|font|c|v|ruby|rt|lang)(?:\b[^>]*)?>|<(?:\d{2,}:)?\d{2}:\d{2}\.\d{3}>", re.I)


def _parse_fps(fps_str: str) -> Fraction | None:
    s = (fps_str or "").strip()
    try:
        if "/" in s:
            n, d = s.split("/", 1)
            dn = int(d)
            if dn <= 0:
                return None
            val = Fraction(int(n), dn)
        else:
            mapping = {
                "23.976": Fraction(24000, 1001),
                "29.97": Fraction(30000, 1001),
                "59.94": Fraction(60000, 1001),
            }
            val = mapping[s] if s in mapping else Fraction(s).limit_denominator(1001)
    except (ValueError, ZeroDivisionError):
        return None
    return val if val > 0 else None


def _safe_int(raw: Any, default: int = 0) -> tuple[int, bool]:
    s = str(raw).strip() if raw is not None else ""
    if not s:
        return default, True
    try:
        return int(s), True
    except ValueError:
        try:
            f = float(s)
            if math.isfinite(f) and f.is_integer():
                return int(f), True
        except ValueError:
            pass
        return default, False


def _safe_float(raw: Any, default: float = 0.0) -> tuple[float, bool]:
    s = str(raw).strip() if raw is not None else ""
    if not s:
        return default, True
    try:
        f = float(s)
        return (f, True) if math.isfinite(f) else (default, False)
    except ValueError:
        return default, False


def _half_second_frames(fps: Fraction) -> int:
    f = float(fps)
    if f <= 25.5:
        return 12
    if f <= 30.5:
        return 15
    if f <= 50.5:
        return 25
    return 30


def _ass_color_to_rgba(raw: str) -> tuple[int, int, int, float] | None:
    """Decode ASS &HAABBGGRR[&] (AA=00 opaque, FF transparent) into (r, g, b, opacity 0..1)."""
    s = raw.strip().upper().rstrip("&")
    if s.startswith("&H"):
        s = s[2:]
    elif s.startswith("H"):
        s = s[1:]
    if len(s) == 6:
        s = "00" + s
    if len(s) != 8 or not re.fullmatch(r"[0-9A-F]{8}", s):
        return None
    aa = int(s[0:2], 16)
    bb = int(s[2:4], 16)
    gg = int(s[4:6], 16)
    rr = int(s[6:8], 16)
    opacity = (255 - aa) / 255.0
    return (rr, gg, bb, opacity)


def _srgb_luminance(r: float, g: float, b: float) -> float:
    def lin(c: float) -> float:
        x = c / 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def _composite_over(fg: tuple[int, int, int, float], bg: tuple[float, float, float]) -> tuple[float, float, float]:
    a = fg[3]
    return (
        fg[0] * a + bg[0] * (1.0 - a),
        fg[1] * a + bg[1] * (1.0 - a),
        fg[2] * a + bg[2] * (1.0 - a),
    )


def _contrast_ratio(rgb1: tuple[float, float, float], rgb2: tuple[float, float, float]) -> float:
    l1 = _srgb_luminance(*rgb1)
    l2 = _srgb_luminance(*rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def _weighted_len(line: str, weighted_cjk: bool) -> float:
    total = 0.0
    for ch in line:
        if unicodedata.category(ch) == "Cf":
            continue
        if weighted_cjk:
            ea = unicodedata.east_asian_width(ch)
            total += 1.0 if ea in ("F", "W") else 0.5
        else:
            total += 1.0
    return total


def _parse_srt(text: str, findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cues: list[dict[str, Any]] = []
    blocks = re.split(r"\r?\n\r?\n+", text.strip())
    prev_idx = 0
    for blk in blocks:
        lines = [l for l in blk.splitlines() if l.strip() != ""]
        if len(lines) < 2:
            continue
        idx_line = lines[0].strip()
        time_idx = 1 if idx_line.isdigit() else 0
        if idx_line.isdigit():
            cur = int(idx_line)
            if cur != prev_idx + 1:
                findings.append({"code": "SRT_NON_MONOTONIC_INDEX", "severity": "low", "cue": cur, "detail": f"Expected index {prev_idx + 1}, got {cur}"})
            prev_idx = cur
        tline = lines[time_idx]
        if "-->" not in tline:
            continue
        left, right = [p.strip() for p in tline.split("-->", 1)]
        m1, m2 = _SRT_TIME_RE.match(left), _SRT_TIME_RE.match(right)
        if not m1 or not m2:
            findings.append({"code": "SRT_BAD_TIMESTAMP", "severity": "blocker", "cue": prev_idx, "detail": f"Malformed SRT timecode: {tline}"})
            continue
        if m1.group(4) != "," or m2.group(4) != ",":
            findings.append({"code": "SRT_DOT_SEPARATOR", "severity": "medium", "cue": prev_idx, "detail": f"SRT must use comma millisecond separator: {tline}"})
        if int(m1.group(2)) >= 60 or int(m1.group(3)) >= 60 or int(m2.group(2)) >= 60 or int(m2.group(3)) >= 60:
            findings.append({"code": "SRT_BAD_TIMESTAMP", "severity": "blocker", "cue": prev_idx, "detail": f"SRT minutes/seconds must be < 60: {tline}"})
            continue
        t_in = int(m1.group(1)) * 3600 + int(m1.group(2)) * 60 + int(m1.group(3)) + int(m1.group(5)) / 1000.0
        t_out = int(m2.group(1)) * 3600 + int(m2.group(2)) * 60 + int(m2.group(3)) + int(m2.group(5)) / 1000.0
        raw_text = "\n".join(lines[time_idx + 1:])
        cues.append({"index": len(cues) + 1, "start": t_in, "end": t_out, "raw": raw_text, "layer": 0, "style": "Default"})
    return cues


def _parse_vtt(text: str, findings: list[dict[str, Any]]) -> list[dict[str, Any]]:
    cues: list[dict[str, Any]] = []
    if not text.lstrip().startswith("WEBVTT"):
        findings.append({"code": "VTT_MISSING_HEADER", "severity": "blocker", "detail": "WebVTT file must start with WEBVTT header"})
    blocks = re.split(r"\r?\n\r?\n+", text.strip())
    for blk in blocks[1:]:
        if blk.startswith(("NOTE", "STYLE", "REGION")):
            continue
        lines = blk.splitlines()
        t_idx = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if t_idx is None:
            continue
        sides = lines[t_idx].split("-->", 1)
        l_toks = sides[0].strip().split()
        r_toks = sides[1].strip().split()
        if not l_toks or not r_toks:
            findings.append({"code": "VTT_BAD_TIMESTAMP", "severity": "blocker", "detail": f"Malformed WebVTT timecode: {lines[t_idx]}"})
            continue
        left, right = l_toks[0], r_toks[0]
        m1, m2 = _VTT_TIME_RE.match(left), _VTT_TIME_RE.match(right)
        if not m1 or not m2:
            findings.append({"code": "VTT_BAD_TIMESTAMP", "severity": "blocker", "detail": f"Malformed WebVTT timecode: {lines[t_idx]}"})
            continue
        if int(m1.group(2)) >= 60 or int(m1.group(3)) >= 60 or int(m2.group(2)) >= 60 or int(m2.group(3)) >= 60:
            findings.append({"code": "VTT_BAD_TIMESTAMP", "severity": "blocker", "detail": f"WebVTT minutes/seconds must be < 60: {lines[t_idx]}"})
            continue
        t_in = int(m1.group(1) or 0) * 3600 + int(m1.group(2)) * 60 + int(m1.group(3)) + int(m1.group(4)) / 1000.0
        t_out = int(m2.group(1) or 0) * 3600 + int(m2.group(2)) * 60 + int(m2.group(3)) + int(m2.group(4)) / 1000.0
        vtt_settings: dict[str, str] = {}
        for tok in r_toks[1:]:
            if ":" in tok:
                sk, sv = tok.split(":", 1)
                vtt_settings[sk.lower()] = sv
        raw_text = "\n".join(lines[t_idx + 1:])
        cues.append({"index": len(cues) + 1, "start": t_in, "end": t_out, "raw": raw_text, "layer": 0, "style": "Default", "vtt_settings": vtt_settings})
    return cues


def _parse_ass(text: str, findings: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, dict[str, str]]]:
    script_info: dict[str, Any] = {}
    styles: dict[str, dict[str, str]] = {}
    cues: list[dict[str, Any]] = []
    section = ""
    style_fields: list[str] = []
    event_fields: list[str] = []

    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith(";"):
            continue
        if s.startswith("[") and s.endswith("]"):
            section = s[1:-1].strip().lower()
            continue
        if section == "script info" and ":" in s:
            k, v = [p.strip() for p in s.split(":", 1)]
            script_info[k] = v
        elif section in ("v4+ styles", "v4 styles"):
            if s.startswith("Format:"):
                style_fields = [p.strip() for p in s.split(":", 1)[1].split(",")]
            elif s.startswith("Style:") and style_fields:
                vals = [p.strip() for p in s.split(":", 1)[1].split(",", len(style_fields) - 1)]
                row = dict(zip(style_fields, vals))
                styles[row.get("Name", "Default")] = row
        elif section == "events":
            if s.startswith("Format:"):
                event_fields = [p.strip() for p in s.split(":", 1)[1].split(",")]
            elif s.startswith("Comment:"):
                continue
            elif s.startswith("Dialogue:") and event_fields:
                vals = [p.strip() for p in s.split(":", 1)[1].split(",", len(event_fields) - 1)]
                row = dict(zip(event_fields, vals))
                m1 = _ASS_TIME_RE.match(row.get("Start", ""))
                m2 = _ASS_TIME_RE.match(row.get("End", ""))
                if not m1 or not m2:
                    findings.append({"code": "ASS_BAD_TIMESTAMP", "severity": "blocker", "detail": f"Malformed ASS time: {row.get('Start')} -> {row.get('End')}"})
                    continue
                if int(m1.group(2)) >= 60 or int(m1.group(3)) >= 60 or int(m2.group(2)) >= 60 or int(m2.group(3)) >= 60:
                    findings.append({"code": "ASS_BAD_TIMESTAMP", "severity": "blocker", "detail": f"ASS minutes/seconds must be < 60: {row.get('Start')} -> {row.get('End')}"})
                    continue
                t_in = int(m1.group(1)) * 3600 + int(m1.group(2)) * 60 + int(m1.group(3)) + int(m1.group(4)) / 100.0
                t_out = int(m2.group(1)) * 3600 + int(m2.group(2)) * 60 + int(m2.group(3)) + int(m2.group(4)) / 100.0
                layer, ok_l = _safe_int(row.get("Layer"), 0)
                mv, ok_mv = _safe_int(row.get("MarginV"), 0)
                ml, ok_ml = _safe_int(row.get("MarginL"), 0)
                mr, ok_mr = _safe_int(row.get("MarginR"), 0)
                if not (ok_l and ok_mv and ok_ml and ok_mr):
                    findings.append({"code": "ASS_BAD_NUMERIC_FIELD", "severity": "medium", "detail": f"Non-integer numeric field in Dialogue event {len(cues) + 1}"})
                cues.append({
                    "index": len(cues) + 1,
                    "start": t_in,
                    "end": t_out,
                    "raw": row.get("Text", ""),
                    "layer": layer,
                    "style": row.get("Style", "Default"),
                    "margin_v": mv,
                    "margin_l": ml,
                    "margin_r": mr,
                })
    return cues, script_info, styles


def _merge_intervals(raw: list[tuple[int, int]]) -> list[tuple[int, int]]:
    if not raw:
        return []
    raw.sort()
    merged: list[tuple[int, int]] = [raw[0]]
    for s, e in raw[1:]:
        ps, pe = merged[-1]
        if s <= pe + 1:
            merged[-1] = (ps, max(pe, e))
        else:
            merged.append((s, e))
    return merged


def _interval_contains(intervals: list[tuple[int, int]], cp: int) -> bool:
    idx = bisect.bisect_right(intervals, (cp, 0x10FFFF)) - 1
    return idx >= 0 and intervals[idx][0] <= cp <= intervals[idx][1]


def _read_opentype_cmap(font_path: str) -> list[tuple[int, int]]:
    """Zero-dependency OpenType/TrueType cmap Format 4 & 12 interval extractor (O(1) memory, supports full CJK blocks)."""
    ranges: list[tuple[int, int]] = []
    try:
        with open(font_path, "rb") as fh:
            data = fh.read()
    except OSError:
        return ranges
    if len(data) < 12:
        return ranges

    offsets: list[int] = []
    try:
        if data[:4] == b"ttcf" and len(data) >= 16:
            num_fonts = struct.unpack(">I", data[8:12])[0]
            for i in range(min(num_fonts, 32)):
                if 16 + 4 * i > len(data):
                    break
                off = struct.unpack(">I", data[12 + 4 * i:16 + 4 * i])[0]
                if off not in offsets:
                    offsets.append(off)
        else:
            offsets.append(0)

        visited_subs: set[tuple[int, int]] = set()
        for font_off in offsets:
            if font_off + 12 > len(data):
                continue
            num_tables = struct.unpack(">H", data[font_off + 4:font_off + 6])[0]
            cmap_off = None
            for i in range(min(num_tables, 512)):
                rec = font_off + 12 + i * 16
                if rec + 16 > len(data):
                    break
                tag, _, off, _ = struct.unpack(">4sIII", data[rec:rec + 16])
                if tag == b"cmap":
                    cmap_off = off
                    break
            if cmap_off is None or cmap_off + 4 > len(data):
                continue
            _, num_sub = struct.unpack(">HH", data[cmap_off:cmap_off + 4])
            for i in range(min(num_sub, 128)):
                srec = cmap_off + 4 + i * 8
                if srec + 8 > len(data):
                    break
                plat, enc, sub_rel = struct.unpack(">HHI", data[srec:srec + 8])
                if plat not in (0, 3):
                    continue
                sub = cmap_off + sub_rel
                if (cmap_off, sub) in visited_subs or sub + 4 > len(data):
                    continue
                visited_subs.add((cmap_off, sub))
                fmt = struct.unpack(">H", data[sub:sub + 2])[0]
                if fmt == 12 and sub + 16 <= len(data):
                    n_groups = struct.unpack(">I", data[sub + 12:sub + 16])[0]
                    for g in range(min(n_groups, 100_000)):
                        goff = sub + 16 + g * 12
                        if goff + 12 > len(data):
                            break
                        s_cp, e_cp, _ = struct.unpack(">III", data[goff:goff + 12])
                        if s_cp > 0x10FFFF:
                            continue
                        e_cp = min(e_cp, 0x10FFFF)
                        if e_cp >= s_cp:
                            ranges.append((s_cp, e_cp))
                elif fmt == 4 and sub + 14 <= len(data):
                    seg_x2 = struct.unpack(">H", data[sub + 6:sub + 8])[0]
                    seg_n = seg_x2 // 2
                    end_off = sub + 14
                    start_off = end_off + seg_x2 + 2
                    if start_off + seg_x2 > len(data):
                        continue
                    for s in range(seg_n):
                        e_cp = struct.unpack(">H", data[end_off + 2 * s:end_off + 2 * s + 2])[0]
                        s_cp = struct.unpack(">H", data[start_off + 2 * s:start_off + 2 * s + 2])[0]
                        if s_cp != 0xFFFF and e_cp >= s_cp:
                            ranges.append((s_cp, min(e_cp, 0x10FFFF)))
    except struct.error:
        pass
    return _merge_intervals(ranges)


def run_lint_subs(
    path: str,
    profile: str = "youtube-long",
    lang: str = "en",
    fps: str = "30",
    cuts: list[float] | None = None,
    fontsdir: str | None = None,
    strict_cps: bool = False,
) -> dict[str, Any]:
    """Deterministically lint SRT, WebVTT, or ASS subtitles."""
    findings: list[dict[str, Any]] = []
    if profile not in VALID_PROFILES:
        return {"status": "BLOCKED", "findings": [{"code": "INVALID_PROFILE", "severity": "blocker", "detail": f"Unknown profile {profile!r}"}], "counts": {"blocker": 1, "high": 0, "medium": 0, "low": 0}}
    fps_frac = _parse_fps(fps)
    if fps_frac is None:
        return {"status": "BLOCKED", "findings": [{"code": "INVALID_FPS", "severity": "blocker", "detail": f"Invalid positive frame rate: {fps!r}"}], "counts": {"blocker": 1, "high": 0, "medium": 0, "low": 0}}
    if not os.path.isfile(path):
        return {"status": "BLOCKED", "findings": [{"code": "FILE_NOT_FOUND", "severity": "blocker", "detail": path}], "counts": {"blocker": 1, "high": 0, "medium": 0, "low": 0}}

    with open(path, "rb") as fh:
        raw_bytes = fh.read()
    if raw_bytes.startswith(codecs.BOM_UTF8):
        findings.append({"code": "UTF8_BOM_PRESENT", "severity": "low", "detail": "UTF-8 BOM present; prefer BOM-less UTF-8 for FFmpeg/libass"})
        raw_bytes = raw_bytes[len(codecs.BOM_UTF8):]
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError as exc:
        return {"status": "BLOCKED", "findings": [{"code": "INVALID_UTF8", "severity": "blocker", "detail": str(exc)}], "counts": {"blocker": 1, "high": 0, "medium": 0, "low": 0}}
    if "\ufffd" in text:
        findings.append({"code": "MOJIBAKE_REPLACEMENT_CHAR", "severity": "blocker", "detail": "Unicode replacement char U+FFFD found"})

    # Security & PII scan on whole subtitle file
    findings.extend(lint_untrusted_text(text, source=f"subtitle:{os.path.basename(path)}"))
    findings.extend(scan_secrets_pii(text, source=f"subtitle:{os.path.basename(path)}"))

    ext = os.path.splitext(path)[1].lower()
    script_info: dict[str, Any] = {}
    styles: dict[str, dict[str, str]] = {}
    if ext in (".ass", ".ssa"):
        cues, script_info, styles = _parse_ass(text, findings)
    elif ext == ".vtt":
        cues = _parse_vtt(text, findings)
    else:
        cues = _parse_srt(text, findings)

    half_s_f = _half_second_frames(fps_frac)
    max_cpl, max_lines, adult_cps, kids_cps, min_dur, max_dur, weighted = LANG_PROFILES.get(lang.lower(), LANG_PROFILES["en"])
    is_vertical = profile in ("vertical-short", "paid-ad-ugc")
    if is_vertical:
        min_dur = min(min_dur, 0.7)
        max_dur = min(max_dur, 4.0)
        if lang.lower() not in ("zh", "ja", "ko"):
            max_cpl = min(max_cpl, 18 if profile == "paid-ad-ugc" else 22)
    cps_cap = kids_cps if strict_cps else adult_cps

    # ASS header, WCAG contrast, RTL/Indic & safe-zone checks
    play_res_x, ok_px = _safe_int(script_info.get("PlayResX"), 0) if script_info else (0, True)
    play_res_y, ok_py = _safe_int(script_info.get("PlayResY"), 0) if script_info else (0, True)
    if not (ok_px and ok_py):
        findings.append({"code": "ASS_BAD_NUMERIC_FIELD", "severity": "high", "detail": "Non-integer PlayResX/PlayResY in [Script Info]"})
    zone_key = "social_ads_strict" if profile == "paid-ad-ugc" else ("social_organic" if profile == "vertical-short" else "16x9_title_safe")
    zx1, zy1, zx2, zy2, zrw, zrh = SAFE_ZONES[zone_key]

    if ext in (".ass", ".ssa"):
        if not play_res_x or not play_res_y:
            findings.append({"code": "ASS_MISSING_PLAYRES", "severity": "blocker", "detail": "ASS missing PlayResX/PlayResY (libass defaults to 384x288!)"})
        if str(script_info.get("WrapStyle", "")).strip() == "3":
            findings.append({"code": "ASS_WRAPSTYLE_3_UNSUPPORTED", "severity": "medium", "detail": "libass does not implement WrapStyle: 3 (falls back to 0); emit explicit \\N breaks"})
        sbs_raw = str(script_info.get("ScaledBorderAndShadow", "")).strip().lower()
        if sbs_raw not in ("yes", "1", "true"):
            findings.append({"code": "ASS_MISSING_SCALED_BORDER", "severity": "medium", "detail": "ASS [Script Info] should set `ScaledBorderAndShadow: yes` so outlines/boxes scale to PlayRes"})
        ymat_raw = str(script_info.get("YCbCr Matrix", "")).strip()
        if ymat_raw.lower() != "tv.709":
            findings.append({"code": "ASS_MISSING_YCBCR_MATRIX", "severity": "medium", "detail": f"ASS [Script Info] should set `YCbCr Matrix: TV.709` for HD Rec.709 color parity (got {ymat_raw or 'unset'!r})"})

        used_styles = {c.get("style", "Default") for c in cues} if cues else set(styles.keys())
        for sname, st in styles.items():
            if used_styles and sname not in used_styles:
                continue
            # Check BBC Fontsize readability floor (~3.5% of PlayResY => >= 67px at 1920h, >= 38px at 1080h; 16:9 BBC floor 67.5px@1080h only as advisory)
            fsize, ok_fs = _safe_float(st.get("Fontsize"), 0.0)
            if ok_fs and play_res_y > 0 and fsize > 0.0 and (fsize / play_res_y) < 0.034:
                findings.append({
                    "code": "ASS_FONTSIZE_BELOW_FLOOR",
                    "severity": "medium",
                    "detail": f"Style '{sname}' Fontsize {fsize:g} at PlayResY={play_res_y} is below readability floor ({0.035 * play_res_y:.0f}px)",
                })
            # Check WCAG 2.2 AA contrast over worst-case #FFFFFF and #000000 video backgrounds (including PrimaryColour alpha!)
            pri = _ass_color_to_rgba(st.get("PrimaryColour", "&H00FFFFFF"))
            out = _ass_color_to_rgba(st.get("OutlineColour", "&H00000000"))
            back = _ass_color_to_rgba(st.get("BackColour", "&H00000000"))
            bstyle, ok_bs = _safe_int(st.get("BorderStyle"), 1)
            outline_w, ok_ow = _safe_float(st.get("Outline"), 0.0)
            shadow_w, ok_sw = _safe_float(st.get("Shadow"), 0.0)
            if not (ok_bs and ok_ow and ok_sw):
                findings.append({"code": "ASS_BAD_NUMERIC_FIELD", "severity": "medium", "detail": f"Style '{sname}' has non-numeric BorderStyle/Outline/Shadow"})
            if not (pri and out and back):
                findings.append({"code": "ASS_INVALID_STYLE_COLOR", "severity": "high", "detail": f"Style '{sname}' has unparseable ASS color value (cannot verify WCAG contrast)"})
            else:
                if bstyle == 3:
                    if outline_w <= 0.0:
                        findings.append({"code": "ASS_BOX_DROPPED_OUTLINE_ZERO", "severity": "blocker", "detail": f"Style '{sname}' uses BorderStyle=3 with Outline=0 (box will not render)"})
                    else:
                        bg_over_white = _composite_over(out, (255.0, 255.0, 255.0))
                        bg_over_black = _composite_over(out, (0.0, 0.0, 0.0))
                        fg_over_w = _composite_over(pri, bg_over_white)
                        fg_over_b = _composite_over(pri, bg_over_black)
                        worst_cr = min(_contrast_ratio(fg_over_w, bg_over_white), _contrast_ratio(fg_over_b, bg_over_black))
                        if worst_cr < 4.5:
                            findings.append({
                                "code": "WCAG_SUBTITLE_CONTRAST_FAIL",
                                "severity": "blocker",
                                "detail": f"Style '{sname}' opaque-box worst-case contrast over #FFF/#000 is {worst_cr:.2f}:1 (< 4.5:1 WCAG AA; use >=75% black box &H40000000 with opaque text)",
                            })
                elif bstyle == 4:
                    bg_over_white = _composite_over(back, (255.0, 255.0, 255.0))
                    bg_over_black = _composite_over(back, (0.0, 0.0, 0.0))
                    fg_over_w = _composite_over(pri, bg_over_white)
                    fg_over_b = _composite_over(pri, bg_over_black)
                    worst_cr = min(_contrast_ratio(fg_over_w, bg_over_white), _contrast_ratio(fg_over_b, bg_over_black))
                    if worst_cr < 4.5:
                        findings.append({
                            "code": "WCAG_SUBTITLE_CONTRAST_FAIL",
                            "severity": "blocker",
                            "detail": f"Style '{sname}' BorderStyle=4 box contrast is {worst_cr:.2f}:1 (< 4.5:1 WCAG AA)",
                        })
                else:
                    if outline_w < 1.5:
                        findings.append({
                            "code": "WCAG_SHADOW_ONLY_FAIL",
                            "severity": "blocker",
                            "detail": f"Style '{sname}' lacks opaque outline/box (BorderStyle={bstyle}, Outline={outline_w:g}, Shadow={shadow_w:g}; fails WCAG 1.4.3 on bright scenes)",
                        })
                    else:
                        out_w = _composite_over(out, (255.0, 255.0, 255.0))
                        out_b = _composite_over(out, (0.0, 0.0, 0.0))
                        fg_w = _composite_over(pri, out_w)
                        fg_b = _composite_over(pri, out_b)
                        worst_cr = min(_contrast_ratio(fg_w, out_w), _contrast_ratio(fg_b, out_b))
                        if worst_cr < 4.5:
                            findings.append({
                                "code": "WCAG_OUTLINE_CONTRAST_FAIL",
                                "severity": "blocker",
                                "detail": f"Style '{sname}' composited outline contrast is {worst_cr:.2f}:1 (< 4.5:1 WCAG AA)",
                            })

            # Safe-zone check for bottom/middle/top-aligned styles when PlayRes is declared
            if play_res_x > 0 and play_res_y > 0:
                align, _ = _safe_int(st.get("Alignment"), 2)
                mv, _ = _safe_int(st.get("MarginV"), 0)
                ml, _ = _safe_int(st.get("MarginL"), 0)
                mr, _ = _safe_int(st.get("MarginR"), 0)
                sy = zrh / play_res_y
                sx = zrw / play_res_x
                if align in (1, 2, 3):
                    y_bottom = zrh - (mv * sy)
                    if y_bottom > zy2:
                        findings.append({
                            "code": "SAFE_ZONE_BOTTOM_COLLISION",
                            "severity": "blocker" if is_vertical else "high",
                            "detail": f"Style '{sname}' bottom edge y={y_bottom:.0f}px exceeds {zone_key} floor y={zy2}px (MarginV={mv})",
                        })
                elif align in (7, 8, 9):
                    y_top = mv * sy
                    if y_top < zy1:
                        findings.append({
                            "code": "SAFE_ZONE_TOP_COLLISION",
                            "severity": "high",
                            "detail": f"Style '{sname}' top edge y={y_top:.0f}px intrudes above {zone_key} ceiling y={zy1}px",
                        })
                elif align in (4, 5, 6) and is_vertical:
                    # Middle alignment ignores MarginV but still must respect left/right UI rails
                    if ml * sx < zx1 or (zrw - mr * sx) > zx2:
                        findings.append({
                            "code": "SAFE_ZONE_SIDE_COLLISION",
                            "severity": "high",
                            "detail": f"Style '{sname}' (middle Alignment={align}) side margins (L={ml}, R={mr}) intrude into {zone_key} x:[{zx1},{zx2}] rail",
                        })
                if is_vertical and align not in (4, 5, 6) and (ml * sx < zx1 or (zrw - mr * sx) > zx2):
                    findings.append({
                        "code": "SAFE_ZONE_SIDE_COLLISION",
                        "severity": "high",
                        "detail": f"Style '{sname}' side margins (L={ml}, R={mr}) intrude into {zone_key} x:[{zx1},{zx2}] rail",
                    })

            if lang.lower() in ("ar", "he", "hi") and str(st.get("Encoding", "")).strip() != "-1":
                findings.append({
                    "code": "ASS_COMPLEX_ENCODING_NOT_AUTO",
                    "severity": "high",
                    "detail": f"Style '{sname}' should set Encoding: -1 for RTL/Indic libass HarfBuzz shaping",
                })

    # Per-cue timing, readability, gap, cut-snap, kinsoku & shaping checks
    by_layer: dict[int, list[dict[str, Any]]] = {}
    all_chars: set[int] = set()
    existing_sec_codes = {f["code"] for f in findings}
    for cue in cues:
        idx = cue["index"]
        t_in, t_out = cue["start"], cue["end"]
        dur = t_out - t_in
        if dur <= 0:
            findings.append({"code": "CUE_NON_POSITIVE_DURATION", "severity": "blocker", "cue": idx, "detail": f"Cue {idx} end <= start ({t_in:.3f} -> {t_out:.3f})"})
            continue

        raw = cue["raw"]
        if ext == ".vtt" and cue.get("vtt_settings"):
            vset = cue["vtt_settings"]
            line_v = vset.get("line", "").split(",", 1)[0]
            pos_v = vset.get("position", "").split(",", 1)[0]
            if line_v.endswith("%"):
                l_pct, ok_lp = _safe_float(line_v[:-1], -1.0)
                if ok_lp and 0.0 <= l_pct <= 100.0:
                    py = (l_pct / 100.0) * zrh
                    if py > zy2:
                        findings.append({"code": "SAFE_ZONE_BOTTOM_COLLISION", "severity": "blocker" if is_vertical else "high", "cue": idx, "detail": f"WebVTT cue {idx} line:{vset.get('line')} (y={py:.0f}px) exceeds {zone_key} floor y={zy2}px"})
                    elif py < zy1:
                        findings.append({"code": "SAFE_ZONE_TOP_COLLISION", "severity": "high", "cue": idx, "detail": f"WebVTT cue {idx} line:{vset.get('line')} (y={py:.0f}px) intrudes above {zone_key} ceiling y={zy1}px"})
            if pos_v.endswith("%"):
                p_pct, ok_pp = _safe_float(pos_v[:-1], -1.0)
                if ok_pp and 0.0 <= p_pct <= 100.0:
                    px = (p_pct / 100.0) * zrw
                    if px < zx1 or px > zx2:
                        findings.append({"code": "SAFE_ZONE_SIDE_COLLISION", "severity": "high", "cue": idx, "detail": f"WebVTT cue {idx} position:{vset.get('position')} (x={px:.0f}px) lies outside {zone_key} x:[{zx1},{zx2}]"})

        if ext in (".ass", ".ssa"):
            sname = cue.get("style", "Default")
            if styles and sname not in styles:
                findings.append({"code": "ASS_UNDEFINED_STYLE", "severity": "high", "cue": idx, "detail": f"Cue {idx} references undefined ASS style {sname!r}"})
            st = styles.get(sname, {})
            st_bstyle, _ = _safe_int(st.get("BorderStyle"), 1)
            an_m = re.search(r"\\an([1-9])\b", raw)
            has_explicit_pos = bool(re.search(r"\\(?:pos|move)\(", raw))
            eff_align = int(an_m.group(1)) if an_m else _safe_int(st.get("Alignment"), 2)[0]
            # Check per-cue Dialogue MarginV/L/R overrides, or inline \an (skipping style MarginV when \pos/\move sets explicit coords)
            if play_res_x > 0 and play_res_y > 0 and (cue.get("margin_v") or cue.get("margin_l") or cue.get("margin_r") or (an_m and not has_explicit_pos)):
                sy = zrh / play_res_y
                sx = zrw / play_res_x
                cmv = cue.get("margin_v") or _safe_int(st.get("MarginV"), 0)[0]
                cml = cue.get("margin_l") or _safe_int(st.get("MarginL"), 0)[0]
                cmr = cue.get("margin_r") or _safe_int(st.get("MarginR"), 0)[0]
                if eff_align in (1, 2, 3) and (zrh - cmv * sy) > zy2:
                    findings.append({"code": "SAFE_ZONE_BOTTOM_COLLISION", "severity": "blocker" if is_vertical else "high", "cue": idx, "detail": f"Cue {idx} (align={eff_align}, MarginV={cmv}) places text at y={zrh - cmv * sy:.0f}px (> {zone_key} floor y={zy2}px)"})
                elif eff_align in (7, 8, 9) and (cmv * sy) < zy1:
                    findings.append({"code": "SAFE_ZONE_TOP_COLLISION", "severity": "high", "cue": idx, "detail": f"Cue {idx} (align={eff_align}, MarginV={cmv}) intrudes above {zone_key} ceiling y={zy1}px"})
                if is_vertical and (cue.get("margin_l") or cue.get("margin_r")) and (cml * sx < zx1 or (zrw - cmr * sx) > zx2):
                    findings.append({"code": "SAFE_ZONE_SIDE_COLLISION", "severity": "high", "cue": idx, "detail": f"Cue {idx} side margins (L={cml}, R={cmr}) intrude into {zone_key} x:[{zx1},{zx2}] rail"})

            # Check explicit \pos(x,y) and \move(x1,y1,x2,y2[,t1,t2]) against safe zone
            if play_res_x > 0 and play_res_y > 0:
                pm = re.search(r"\\pos\(\s*(-?(?:\d+(?:\.\d+)?|\.\d+))\s*,\s*(-?(?:\d+(?:\.\d+)?|\.\d+))\s*\)", raw)
                if pm:
                    px = float(pm.group(1)) * (zrw / play_res_x)
                    py = float(pm.group(2)) * (zrh / play_res_y)
                    if not (zx1 <= px <= zx2 and zy1 <= py <= zy2):
                        findings.append({
                            "code": "CUE_POS_OUTSIDE_SAFE_ZONE",
                            "severity": "blocker" if is_vertical else "high",
                            "cue": idx,
                            "detail": f"Cue {idx} \\pos({px:.0f},{py:.0f}) lies outside {zone_key} x:[{zx1},{zx2}] y:[{zy1},{zy2}]",
                        })
                mm = re.search(r"\\move\(\s*(-?(?:\d+(?:\.\d+)?|\.\d+))\s*,\s*(-?(?:\d+(?:\.\d+)?|\.\d+))\s*,\s*(-?(?:\d+(?:\.\d+)?|\.\d+))\s*,\s*(-?(?:\d+(?:\.\d+)?|\.\d+))", raw)
                if mm:
                    pts = [
                        (float(mm.group(1)) * (zrw / play_res_x), float(mm.group(2)) * (zrh / play_res_y)),
                        (float(mm.group(3)) * (zrw / play_res_x), float(mm.group(4)) * (zrh / play_res_y)),
                    ]
                    for mpx, mpy in pts:
                        if not (zx1 <= mpx <= zx2 and zy1 <= mpy <= zy2):
                            findings.append({
                                "code": "CUE_POS_OUTSIDE_SAFE_ZONE",
                                "severity": "blocker" if is_vertical else "high",
                                "cue": idx,
                                "detail": f"Cue {idx} \\move endpoint ({mpx:.0f},{mpy:.0f}) lies outside {zone_key} x:[{zx1},{zx2}] y:[{zy1},{zy2}]",
                            })
                            break

            # Check inline contrast-destroying override tags (respect BorderStyle=4 BackColour box; scan all tags via finditer)
            inline_contrast_hit = False
            for blk in _ASS_TAG_RE.findall(raw):
                if inline_contrast_hit:
                    break
                if st_bstyle != 4 and re.search(r"\\(?:x|y)?bord\s*0+(?:\.0+)?(?![0-9])", blk):
                    findings.append({"code": "WCAG_INLINE_CONTRAST_OVERRIDE", "severity": "blocker", "cue": idx, "detail": f"Cue {idx} uses inline zero-border override, stripping subtitle box/outline contrast"})
                    inline_contrast_hit = True
                    break
                for a1 in re.finditer(r"\\(?:1a|alpha)&H([0-9A-Fa-f]{2})&?", blk):
                    if int(a1.group(1), 16) >= 0x80:
                        findings.append({"code": "WCAG_INLINE_CONTRAST_OVERRIDE", "severity": "blocker", "cue": idx, "detail": f"Cue {idx} sets primary text transparency {a1.group(0)} (fails WCAG contrast)"})
                        inline_contrast_hit = True
                        break
                if inline_contrast_hit:
                    break
                box_alpha_pat = r"\\4a&H([0-9A-Fa-f]{2})&?" if st_bstyle == 4 else r"\\3a&H([0-9A-Fa-f]{2})&?"
                for abox in re.finditer(box_alpha_pat, blk):
                    if int(abox.group(1), 16) >= 0x80:
                        findings.append({"code": "WCAG_INLINE_CONTRAST_OVERRIDE", "severity": "blocker", "cue": idx, "detail": f"Cue {idx} dilutes box/outline opacity with {abox.group(0)} (<50% opacity fails WCAG 4.5:1)"})
                        inline_contrast_hit = True
                        break

            # Check inline tag mid-Arabic/Devanagari word
            if re.search(r"[\u0600-\u06FF\u0900-\u097F]\{[^}]+\}[\u0600-\u06FF\u0900-\u097F]", raw):
                findings.append({"code": "ASS_TAG_MID_SHAPED_WORD", "severity": "high", "cue": idx, "detail": f"Cue {idx} places ASS override tag mid-Arabic/Indic word (breaks HarfBuzz shaping)"})

        cleaned = _ASS_TAG_RE.sub("", raw)
        cleaned = _KNOWN_SUB_TAG_RE.sub("", cleaned)
        cleaned = cleaned.replace("\\h", " ")
        # Re-scan tag-stripped cue text to catch tag-split prompt injections or leaked secrets
        for sf in lint_untrusted_text(cleaned, source=f"subtitle:{os.path.basename(path)}:cue{idx}") + scan_secrets_pii(cleaned, source=f"subtitle:{os.path.basename(path)}:cue{idx}"):
            if sf["code"] not in existing_sec_codes:
                sf["cue"] = idx
                findings.append(sf)
                existing_sec_codes.add(sf["code"])
        lines = [l.strip() for l in re.split(r"\\N|\\n|\r?\n", cleaned) if l.strip()]
        if not lines:
            continue

        if len(lines) > max_lines:
            findings.append({"code": "TXT_MAX_LINES", "severity": "medium", "cue": idx, "detail": f"Cue {idx} has {len(lines)} lines (max {max_lines})"})
        for li, ln in enumerate(lines):
            wlen = _weighted_len(ln, weighted)
            if wlen > max_cpl:
                findings.append({"code": "TXT_MAX_CPL", "severity": "high", "cue": idx, "detail": f"Cue {idx} line {li+1} has {wlen:g} chars (max {max_cpl})"})
            if lang.lower() in ("zh", "ja"):
                if ln[0] in KINSOKU_NO_START:
                    findings.append({"code": "TXT_KINSOKU_LINE_START", "severity": "high", "cue": idx, "detail": f"Cue {idx} line {li+1} starts with forbidden CJK char {ln[0]!r}"})
                if ln[-1] in KINSOKU_NO_END:
                    findings.append({"code": "TXT_KINSOKU_LINE_END", "severity": "high", "cue": idx, "detail": f"Cue {idx} line {li+1} ends with forbidden CJK char {ln[-1]!r}"})
                if "\u22ef" in ln:
                    findings.append({"code": "TXT_ZH_BAD_ELLIPSIS", "severity": "low", "cue": idx, "detail": f"Cue {idx} uses U+22EF instead of U+2026"})
            if lang.lower() == "zh" and ln.endswith("。"):
                findings.append({"code": "TXT_ZH_TRAILING_PERIOD", "severity": "low", "cue": idx, "detail": f"Cue {idx} line {li+1} ends with full-width period '。' (omit sentence-final period per Netflix zh style)"})
            for ch in ln:
                cp = ord(ch)
                if cp > 32:
                    all_chars.add(cp)
                if ext in (".ass", ".ssa") and 0x1F300 <= cp <= 0x1FAFF:
                    findings.append({"code": "ASS_COLOR_EMOJI_UNSUPPORTED", "severity": "medium", "cue": idx, "detail": f"Cue {idx} contains color emoji U+{cp:04X} (unsupported in libass)"})

        vis_chars = sum(_weighted_len(ln, weighted) for ln in lines)
        cps = vis_chars / dur
        if cps > cps_cap:
            findings.append({
                "code": "TXT_CPS_EXCEEDED",
                "severity": "high" if cps > cps_cap + 3.0 else "medium",
                "cue": idx,
                "detail": f"Cue {idx} reading speed {cps:.1f} CPS exceeds {cps_cap:g} CPS ceiling ({vis_chars:g} chars in {dur:.2f}s)",
            })
        if dur < min_dur - 1e-3:
            findings.append({"code": "DUR_TOO_SHORT", "severity": "medium", "cue": idx, "detail": f"Cue {idx} duration {dur:.3f}s < {min_dur:.3f}s floor"})
        elif dur > max_dur + 1e-3:
            findings.append({"code": "DUR_TOO_LONG", "severity": "medium", "cue": idx, "detail": f"Cue {idx} duration {dur:.2f}s > {max_dur:.1f}s ceiling"})

        # Shot-cut snapping check (when cut list supplied)
        if cuts:
            f_in = round(Fraction(str(round(t_in, 6))) * fps_frac)
            f_out = round(Fraction(str(round(t_out, 6))) * fps_frac)
            for tc in cuts:
                fc = round(Fraction(str(round(tc, 6))) * fps_frac)
                if f_out == fc:
                    findings.append({"code": "CUT_SNAP_OUT_RED_ZONE", "severity": "medium", "cue": idx, "detail": f"Cue {idx} ends directly on cut {tc:.2f}s (snap to cut-2f)"})
                elif 0 < (fc - f_out) < half_s_f and (fc - f_out) != 2:
                    findings.append({"code": "CUT_SNAP_OUT_RED_ZONE", "severity": "medium", "cue": idx, "detail": f"Cue {idx} ends {fc - f_out}f before cut {tc:.2f}s (snap to cut-2f)"})
                if 0 < (f_in - fc) < half_s_f:
                    findings.append({"code": "CUT_SNAP_IN_RED_ZONE", "severity": "medium", "cue": idx, "detail": f"Cue {idx} starts {f_in - fc}f after cut {tc:.2f}s (snap to cut)"})
                if f_in < fc < f_out and ((fc - f_in) < half_s_f or (f_out - fc) < half_s_f):
                    findings.append({"code": "CUT_STRADDLE_RED_ZONE", "severity": "medium", "cue": idx, "detail": f"Cue {idx} straddles cut {tc:.2f}s by < {half_s_f}f ({fc - f_in}f before, {f_out - fc}f after)"})

        by_layer.setdefault(cue["layer"], []).append(cue)

    # Inter-cue overlap & rational 2-frame / flicker-band gap check per layer (tracking running max-end cue!)
    for layer, lcues in by_layer.items():
        lcues.sort(key=lambda c: (c["start"], c["end"]))
        if not lcues:
            continue
        active = lcues[0]
        for b in lcues[1:]:
            if b["start"] < active["end"] - 1e-4:
                findings.append({
                    "code": "TIME_OVERLAP",
                    "severity": "blocker",
                    "cue": b["index"],
                    "detail": f"Layer {layer} cue {b['index']} ({b['start']:.3f}s) overlaps cue {active['index']} ({active['end']:.3f}s)",
                })
            else:
                gap_f = round((Fraction(str(round(b["start"], 6))) - Fraction(str(round(active["end"], 6)))) * fps_frac)
                if 0 <= gap_f < 2:
                    findings.append({"code": "GAP_BELOW_2_FRAMES", "severity": "medium", "cue": b["index"], "detail": f"Gap {gap_f}f between cues {active['index']} & {b['index']} (< 2-frame minimum)"})
                elif 3 <= gap_f < half_s_f:
                    findings.append({"code": "GAP_FLICKER_BAND", "severity": "high", "cue": b["index"], "detail": f"Gap {gap_f}f between cues {active['index']} & {b['index']} falls in forbidden 3..{half_s_f - 1}f flicker band"})
            if b["end"] > active["end"]:
                active = b

    # Optional zero-dep OpenType cmap tofu check (interval-based: zero memory bomb, full CJK coverage!)
    if fontsdir and os.path.isdir(fontsdir):
        all_intervals: list[tuple[int, int]] = []
        for fn in os.listdir(fontsdir):
            if fn.lower().endswith((".ttf", ".otf", ".ttc", ".otc")):
                all_intervals.extend(_read_opentype_cmap(os.path.join(fontsdir, fn)))
        merged = _merge_intervals(all_intervals)
        if merged:
            missing = sorted(cp for cp in all_chars if not _interval_contains(merged, cp))
            if missing:
                sample = "".join(chr(cp) for cp in missing[:8])
                findings.append({
                    "code": "FONT_TOFU_MISSING_GLYPHS",
                    "severity": "blocker",
                    "detail": f"{len(missing)} subtitle codepoint(s) missing from fonts in {fontsdir}: {sample!r}",
                })

    counts = {sev: sum(1 for f in findings if f["severity"] == sev) for sev in ("blocker", "high", "medium", "low")}
    return {
        "status": "BLOCKED" if counts["blocker"] > 0 else ("NEEDS_WORK" if counts["high"] > 0 else "OK"),
        "cue_count": len(cues),
        "profile": profile,
        "lang": lang,
        "fps": str(fps_frac),
        "findings": findings,
        "counts": counts,
    }
