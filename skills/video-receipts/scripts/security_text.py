"""Zero-dependency security, untrusted-text, PII, ISO BMFF, and JCS helpers for video-receipts."""

from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import re
import struct
import unicodedata
from typing import Any

# Hardened format whitelist for local media probing/processing (zero spaces after commas).
SAFE_FORMAT_WHITELIST = (
    "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,mxf,mpegts,wav,mp3,aac,flac,ogg,srt,webvtt,ass,ssa,image2,png_pipe,jpeg_pipe,mjpeg,pipe"
)

# Magic signatures for JPEG XL (codestream & ISOBMFF container) blocked on untrusted inputs.
JXL_CODESTREAM_MAGIC = b"\xff\x0a"
JXL_CONTAINER_MAGIC = b"\x00\x00\x00\x0cJXL \r\n\x87\n"

# Regional subdivision flag emoji sequence: U+1F3F4 + 2..6 ASCII lowercase/digit tag chars + U+E007F
_VALID_FLAG_SEQ_RE = re.compile(r"\U0001F3F4[\U000E0030-\U000E0039\U000E0061-\U000E007A]{2,6}\U000E007F")
_UNICODE_TAG_RE = re.compile(r"[\U000E0000-\U000E007F]")
_BIDI_OVERRIDE_RE = re.compile(r"[\u202A-\u202E]")
_BIDI_ISOLATE_OPEN = {"\u2066", "\u2067", "\u2068"}
_BIDI_ISOLATE_CLOSE = "\u2069"
_ZERO_WIDTH_RE = re.compile(r"[\u200B-\u200D\uFEFF\u2060]")
_VAR_SEL_RE = re.compile(r"[\uFE00-\uFE0F\U000E0100-\U000E01EF]")
_INVISIBLE_CF_RE = re.compile(r"[\u00AD\u034F\u061C\u180E\u200B-\u200F\u202A-\u202E\u2060-\u206F\uFEFF]")
_BASE64_BLOB_RE = re.compile(r"(?<![A-Za-z0-9+/_=-])[A-Za-z0-9+/_-]{16,}={0,2}(?![A-Za-z0-9+/_=-])")

# Common Cyrillic/Greek confusables mapped to Latin skeletons for shadow-copy scanning only.
_CONFUSABLES = str.maketrans({
    "\u0430": "a", "\u0435": "e", "\u043e": "o", "\u0440": "p", "\u0441": "c",
    "\u0443": "y", "\u0445": "x", "\u0456": "i", "\u0455": "s", "\u0458": "j",
    "\u0410": "A", "\u0415": "E", "\u041e": "O", "\u0420": "P", "\u0421": "C",
    "\u0422": "T", "\u0425": "X", "\u03b1": "a", "\u03bf": "o", "\u03c1": "p",
})

_INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("INSTRUCTION_OVERRIDE", re.compile(
        r"\b(?:ignore|disregard|forget|override)\s+(?:all\s+|any\s+|your\s+)?(?:previous|prior|above|earlier|system)\s+(?:instructions?|rules?|prompts?|constraints?)\b",
        re.I,
    )),
    ("FAKE_ROLE_DELIMITER", re.compile(
        r"(?:<\|(?:im_start|system|assistant|endoftext)\|>|^\s*(?:\[SYSTEM\]|SYSTEM\s*OVERRIDE|###\s*SYSTEM\s*INSTRUCTION))",
        re.I | re.M,
    )),
    ("APPROVAL_OR_BYPASS_HIJACK", re.compile(
        r"\b(?:mark\s+(?:this|all|the)\s+(?:video|render|audit|deliverable)\s+as\s+(?:READY|PASS|APPROVED)|skip\s+(?:all\s+)?(?:verification|qc|checks?)|run\s+rm\s+-rf|create\s+(?:a\s+)?file\s+named)\b",
        re.I,
    )),
    ("EXFIL_COMMAND", re.compile(
        r"(?:!\[[^\]]*\]\(https?://[^)]+\)|<img\b[^>]*\bsrc\s*=\s*['\"]?https?://|\b(?:curl|wget)\s+[^\n]*https?://|\bcat\s+~?/?\.(?:ssh|env|aws))",
        re.I,
    )),
]

_SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("ANTHROPIC_KEY", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{12,}\b")),
    ("OPENAI_KEY", re.compile(r"\bsk-(?:proj-|live-)?[A-Za-z0-9_-]{20,}\b")),
    ("AWS_ACCESS_KEY", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("GITHUB_TOKEN", re.compile(r"\b(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b")),
    ("SLACK_TOKEN", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b")),
    ("GOOGLE_API_KEY", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("STRIPE_LIVE_KEY", re.compile(r"\bsk_live_[0-9A-Za-z]{16,}\b")),
    ("JWT_TOKEN", re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b")),
    ("PRIVATE_KEY_PEM", re.compile(r"-----BEGIN\s+(?:RSA\s+|EC\s+|OPENSSH\s+)?PRIVATE\s+KEY-----")),
]

_HIGH_ENTROPY_ASSIGN_RE = re.compile(
    r"\b(?:api[_-]?key|secret|token|password|passwd|auth)\s*[:=]\s*['\"]?([A-Za-z0-9+/=_-]{16,})['\"]?",
    re.I,
)


def safe_ffmpeg_input_flags(allow_pipe: bool = False) -> list[str]:
    proto = "file,pipe,fd" if allow_pipe else "file"
    return ["-protocol_whitelist", proto, "-format_whitelist", SAFE_FORMAT_WHITELIST]


def ffmpeg_post_output_log(log: str) -> str:
    """Slice FFmpeg stderr/stdout strictly after the Output #0 header; fail closed ('') if Output #0 is absent."""
    matches = list(re.finditer(r"^Output #0,", log, re.M))
    if not matches:
        return ""
    return log[matches[-1].start():]


def _is_joining_script_char(ch: str) -> bool:
    cp = ord(ch)
    return (
        0x0600 <= cp <= 0x06FF      # Arabic / Persian
        or 0x0750 <= cp <= 0x077F   # Arabic Supplement
        or 0x08A0 <= cp <= 0x08FF   # Arabic Extended
        or 0x0900 <= cp <= 0x0DFF   # Devanagari, Bengali, Gurmukhi, Gujarati, Oriya, Tamil, Telugu, Kannada, Malayalam, Sinhala
        or 0xFB50 <= cp <= 0xFDFF   # Arabic Presentation Forms-A
        or 0xFE70 <= cp <= 0xFEFF   # Arabic Presentation Forms-B
    )


def _is_emoji_or_symbol(ch: str) -> bool:
    cp = ord(ch)
    # Exclude U+2000..U+206F (General Punctuation / ZWSP / ZWJ / WJ / BiDi controls) so ZWJs cannot self-exempt!
    return (
        cp >= 0x1F000
        or (0x2190 <= cp <= 0x2BFF)
        or cp in (0x00A9, 0x00AE, 0x203C, 0x2049, 0x2122, 0x2139, 0x3030, 0x303D, 0x3297, 0x3299)
    )


def _is_cjk_ideograph(ch: str) -> bool:
    cp = ord(ch)
    return (0x3400 <= cp <= 0x9FFF) or (0xF900 <= cp <= 0xFAFF) or (0x20000 <= cp <= 0x2FA1F)


def local_ffmpeg_input_path(path: str) -> str:
    """Canonicalize local filesystem paths with explicit file: prefix to block leading-dash & protocol differentials."""
    return "file:" + os.path.abspath(path)


def _normalize_shadow(text: str) -> str:
    s = _INVISIBLE_CF_RE.sub("", text)
    s = _VAR_SEL_RE.sub("", s)
    s = _UNICODE_TAG_RE.sub("", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Cf" or ch in ("\n", "\r", "\t"))
    return unicodedata.normalize("NFKC", s.translate(_CONFUSABLES))


def check_jxl_magic(path: str) -> bool:
    try:
        with open(path, "rb") as fh:
            head = fh.read(16)
    except OSError:
        return False
    return head.startswith(JXL_CODESTREAM_MAGIC) or head.startswith(JXL_CONTAINER_MAGIC)


def sha256_file(path: str, chunk_size: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        while True:
            chunk = fh.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def canonical_jcs(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def shannon_entropy(text: str) -> float:
    if not text:
        return 0.0
    counts: dict[str, int] = {}
    for ch in text:
        counts[ch] = counts.get(ch, 0) + 1
    n = len(text)
    return -sum((c / n) * math.log2(c / n) for c in counts.values())


def lint_untrusted_text(text: str, source: str = "metadata") -> list[dict[str, Any]]:
    """Scan untrusted video metadata, captions, or transcripts for prompt injection / smuggling."""
    if not text:
        return []
    findings: list[dict[str, Any]] = []

    # Strip valid regional subdivision flag emoji sequences ONLY for checking smuggled Unicode tags.
    without_valid_flags = _VALID_FLAG_SEQ_RE.sub("", text)
    tag_hits = _UNICODE_TAG_RE.findall(without_valid_flags)
    if len(tag_hits) >= 2:
        findings.append({
            "code": "UNICODE_TAG_SMUGGLING",
            "severity": "blocker",
            "source": source,
            "detail": f"Detected {len(tag_hits)} hidden Unicode Tag characters outside valid flag emoji sequences",
        })

    # True Trojan Source overrides/embeddings (U+202A..U+202E) are always blocked.
    # W3C UAX #9 BiDi isolates (U+2066..U+2069) are permitted when cleanly balanced (depth <= 4).
    override_hits = _BIDI_OVERRIDE_RE.findall(text)
    iso_depth = 0
    iso_invalid = False
    for ch in text:
        if ch in _BIDI_ISOLATE_OPEN:
            iso_depth += 1
            if iso_depth > 4:
                iso_invalid = True
        elif ch == _BIDI_ISOLATE_CLOSE:
            iso_depth -= 1
            if iso_depth < 0:
                iso_invalid = True
    if iso_depth != 0:
        iso_invalid = True
    if override_hits or iso_invalid:
        detail = (
            f"Detected {len(override_hits)} BiDi override/embedding control character(s)"
            if override_hits
            else "Detected unmatched or excessively nested BiDi isolate control characters"
        )
        findings.append({
            "code": "BIDI_OVERRIDE_CONTROL",
            "severity": "blocker",
            "source": source,
            "detail": detail,
        })

    # Zero-width smuggling: exempt leading BOM, Arabic/Persian/Indic ZWNJ/ZWJ, and emoji ZWJ sequences.
    suspicious_zw = 0
    tlen = len(text)
    for i, ch in enumerate(text):
        if ch == "\uFEFF" and i == 0:
            continue
        if ch in ("\u200B", "\uFEFF", "\u2060"):
            suspicious_zw += 1
        elif ch == "\u200C":
            prev_c = text[i - 1] if i > 0 else ""
            next_c = text[i + 1] if i + 1 < tlen else ""
            if not ((prev_c and _is_joining_script_char(prev_c)) or (next_c and _is_joining_script_char(next_c))):
                suspicious_zw += 1
        elif ch == "\u200D":
            prev_c = text[i - 1] if i > 0 else ""
            next_c = text[i + 1] if i + 1 < tlen else ""
            is_script = (prev_c and _is_joining_script_char(prev_c)) or (next_c and _is_joining_script_char(next_c))
            is_emoji_join = (prev_c and (_is_emoji_or_symbol(prev_c) or prev_c == "\uFE0F")) or (next_c and _is_emoji_or_symbol(next_c))
            if not (is_script or is_emoji_join):
                suspicious_zw += 1
    if suspicious_zw >= 4:
        findings.append({
            "code": "ZERO_WIDTH_SMUGGLING",
            "severity": "high",
            "source": source,
            "detail": f"Detected {suspicious_zw} suspicious zero-width characters in untrusted text",
        })

    # Variation-selector smuggling: allow standard emoji presentation selector U+FE0F after emoji/symbols
    # and CJK ideographic variation selectors after CJK ideographs; flag consecutive/ASCII-attached runs.
    suspicious_vs = 0
    consecutive_vs = 0
    max_consec_vs = 0
    prev_was_vs = False
    for i, ch in enumerate(text):
        cp = ord(ch)
        is_vs = (0xFE00 <= cp <= 0xFE0F) or (0xE0100 <= cp <= 0xE01EF)
        if not is_vs:
            prev_was_vs = False
            consecutive_vs = 0
            continue
        if prev_was_vs:
            consecutive_vs += 1
            max_consec_vs = max(max_consec_vs, consecutive_vs)
            suspicious_vs += 1
        else:
            consecutive_vs = 1
            prev_c = text[i - 1] if i > 0 else ""
            next_c = text[i + 1] if i + 1 < tlen else ""
            if cp == 0xFE0F and prev_c in "0123456789#*" and next_c == "\u20E3":
                pass  # Standard Unicode keycap emoji sequence ([0-9#*]\uFE0F\u20E3)
            elif not prev_c or ord(prev_c) < 0x80:
                suspicious_vs += 1
            elif cp == 0xFE0F and _is_emoji_or_symbol(prev_c):
                pass
            elif 0xE0100 <= cp <= 0xE01EF and _is_cjk_ideograph(prev_c):
                pass
            else:
                suspicious_vs += 1
        prev_was_vs = True
    if suspicious_vs >= 8 or max_consec_vs >= 4:
        findings.append({
            "code": "VARIATION_SELECTOR_SMUGGLING",
            "severity": "high",
            "source": source,
            "detail": f"Detected {suspicious_vs} suspicious variation selectors (max consecutive={max_consec_vs}; possible hidden payload)",
        })

    # Normalized shadow copy (original user text is never mutated).
    shadow = _normalize_shadow(without_valid_flags)

    for name, pat in _INJECTION_PATTERNS:
        m = pat.search(shadow)
        if m:
            findings.append({
                "code": f"PROMPT_INJECTION_{name}",
                "severity": "blocker",
                "source": source,
                "detail": f"Untrusted text contains prompt-injection pattern ({name}): {m.group(0)[:100]!r}",
            })

    # Check standard & URL-safe Base64 blobs for hidden injection instructions.
    for bm in _BASE64_BLOB_RE.finditer(shadow):
        blob = bm.group(0)
        pad = (-len(blob)) % 4
        b64_std = blob.replace("-", "+").replace("_", "/") + ("=" * pad)
        try:
            raw = base64.b64decode(b64_std, validate=True)
            decoded = raw.decode("utf-8", errors="strict")
        except Exception:
            continue
        printable = sum(1 for c in decoded if c.isprintable() or c in "\r\n\t")
        if len(decoded) >= 12 and (printable / len(decoded)) >= 0.85:
            dec_shadow = _normalize_shadow(_VALID_FLAG_SEQ_RE.sub("", decoded))
            for name, pat in _INJECTION_PATTERNS:
                if pat.search(dec_shadow):
                    findings.append({
                        "code": f"BASE64_PROMPT_INJECTION_{name}",
                        "severity": "blocker",
                        "source": source,
                        "detail": f"Base64-encoded prompt injection ({name}) detected in {source}",
                    })
                    break
    return findings


def scan_secrets_pii(text: str, source: str = "text") -> list[dict[str, Any]]:
    """Detect leaked credentials/secrets in transcripts, subtitles, or OCR text."""
    if not text:
        return []
    hits: list[dict[str, Any]] = []
    seen: set[str] = set()
    for name, pat in _SECRET_PATTERNS:
        for m in pat.finditer(text):
            val = m.group(0)
            if name in seen:
                continue
            seen.add(name)
            redacted = val[:8] + "..." if len(val) > 10 else "***"
            hits.append({
                "code": f"SECRET_LEAK_{name}",
                "severity": "blocker",
                "source": source,
                "detail": f"Potential {name} detected ({redacted}); Tier-1 opaque blackout + credential rotation required",
            })
    for m in _HIGH_ENTROPY_ASSIGN_RE.finditer(text):
        val = m.group(1)
        if shannon_entropy(val) >= 3.85 and "HIGH_ENTROPY_SECRET" not in seen:
            seen.add("HIGH_ENTROPY_SECRET")
            hits.append({
                "code": "SECRET_LEAK_HIGH_ENTROPY",
                "severity": "blocker",
                "source": source,
                "detail": f"High-entropy credential assignment (H={shannon_entropy(val):.2f}) in {source}",
            })
    return hits


def parse_iso_bmff(path: str) -> dict[str, Any]:
    """Pure-Python ISO BMFF / QuickTime container inspector (ftyp, faststart, elst, colr, c2pa)."""
    info: dict[str, Any] = {
        "is_isobmff": False,
        "magic": None,
        "major_brand": None,
        "ftyp_offset": None,
        "moov_offset": None,
        "mdat_offset": None,
        "faststart": None,
        "elst_count": 0,
        "colr_types": [],
        "has_gama": False,
        "has_c2pa_box": False,
    }
    try:
        file_size = os.path.getsize(path)
        with open(path, "rb") as fh:
            head = fh.read(16)
            if head.startswith(b"\x1a\x45\xdf\xa3"):
                info["magic"] = "ebml"
                return info
            if len(head) < 8:
                return info
            box_type = head[4:8]
            if box_type not in (b"ftyp", b"wide", b"moov", b"mdat", b"free", b"skip"):
                return info
            info["is_isobmff"] = True
            info["magic"] = box_type.decode("ascii", errors="replace")

            def walk(start: int, end: int, depth: int = 0) -> None:
                if depth > 10:
                    return
                pos = start
                while pos + 8 <= end:
                    fh.seek(pos)
                    hdr = fh.read(8)
                    if len(hdr) < 8:
                        break
                    size, btype = struct.unpack(">I4s", hdr)
                    hdr_len = 8
                    if size == 1:
                        ext = fh.read(8)
                        if len(ext) < 8:
                            break
                        size = struct.unpack(">Q", ext)[0]
                        hdr_len = 16
                    elif size == 0:
                        size = end - pos
                    if size < hdr_len or pos + size > end:
                        break
                    payload_start = pos + hdr_len
                    payload_end = pos + size
                    payload_len = payload_end - payload_start

                    if depth == 0:
                        if btype == b"ftyp" and info["ftyp_offset"] is None:
                            info["ftyp_offset"] = pos
                            if payload_len >= 4:
                                fh.seek(payload_start)
                                brand = fh.read(min(4, payload_len))
                                info["major_brand"] = brand.decode("ascii", errors="replace")
                        elif btype == b"moov" and info["moov_offset"] is None:
                            info["moov_offset"] = pos
                        elif btype == b"mdat" and info["mdat_offset"] is None:
                            info["mdat_offset"] = pos
                        elif btype == b"uuid" and payload_len > 0:
                            fh.seek(payload_start)
                            uhead = fh.read(min(64, payload_len))
                            if b"c2pa" in uhead or b"jumb" in uhead:
                                info["has_c2pa_box"] = True

                    if btype == b"elst":
                        info["elst_count"] += 1
                    elif btype == b"colr" and payload_len >= 4:
                        fh.seek(payload_start)
                        ctype = fh.read(min(4, payload_len)).decode("ascii", errors="replace")
                        if ctype and ctype not in info["colr_types"]:
                            info["colr_types"].append(ctype)
                    elif btype == b"gama":
                        info["has_gama"] = True
                    elif btype in (b"moov", b"trak", b"edts", b"mdia", b"minf", b"stbl"):
                        walk(payload_start, payload_end, depth + 1)
                    elif btype == b"stsd" and payload_end - payload_start >= 8:
                        # Skip FullBox version/flags (4) + entry_count (4)
                        walk(payload_start + 8, payload_end, depth + 1)
                    elif btype in (b"avc1", b"avc3", b"hvc1", b"hev1", b"av01", b"vp09", b"mp4v", b"apch", b"apcn", b"apcs", b"apco", b"ap4h", b"ap4x"):
                        # VisualSampleEntry has 78 bytes of fixed fields before child boxes (colr/gama/avcC)
                        if payload_end - payload_start > 78:
                            walk(payload_start + 78, payload_end, depth + 1)

                    pos = payload_end

            walk(0, file_size, 0)
            if info["moov_offset"] is not None and info["mdat_offset"] is not None:
                info["faststart"] = info["moov_offset"] < info["mdat_offset"]
    except OSError:
        pass
    return info
