"""Static preflight linter ('prove'-style) for raw FFmpeg commands and filtergraphs."""

from __future__ import annotations

import re
import shlex
from typing import Any


def _extract_filter_blocks(text: str, name: str) -> list[str]:
    """Extract filter option strings for `<name>=...` (or bare `<name>`) respecting single quotes and escapes."""
    blocks: list[str] = []
    pat = re.compile(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?=\s*[=,;\[\]\"\s]|$)")
    n = len(text)
    for m in pat.finditer(text):
        i = m.end()
        while i < n and text[i] in " \t":
            i += 1
        if i >= n or text[i] != "=":
            blocks.append("")
            continue
        i += 1
        start = i
        in_sq = False
        esc = False
        while i < n:
            ch = text[i]
            if esc:
                esc = False
                i += 1
                continue
            if ch == "\\" and not in_sq:
                esc = True
                i += 1
                continue
            if ch == "'":
                in_sq = not in_sq
                i += 1
                continue
            if not in_sq and ch in (",", ";", '"', "]", "\n"):
                break
            i += 1
        blocks.append(text[start:i])
    return blocks


def _split_ffmpeg_commands(text: str) -> list[str]:
    """Split multi-command shell scripts into individual command segments (joining backslash continuations)."""
    joined = re.sub(r"\\\r?\n", " ", text)
    cmds: list[str] = []
    for raw_line in joined.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        cmds.append(line)
    return cmds or [text]


def _check_per_input_protocol_whitelist(cmd_line: str) -> bool:
    """Return True if every non-lavfi `-i` input is preceded by a restrictive local-only `-protocol_whitelist`."""
    try:
        toks = shlex.split(cmd_line)
    except ValueError:
        return bool(re.search(r"-protocol_whitelist\s+(?:file|file,pipe|pipe,file)(?:\s|$)", cmd_line))
    allowed_protos = {"file", "pipe", "crypto"}
    seen_ffmpeg = False
    cur_wl_ok = False
    cur_is_lavfi = False
    checked_any = False
    i = 0
    while i < len(toks):
        t = toks[i]
        if os.path.basename(t) in ("ffmpeg", "ffprobe"):
            seen_ffmpeg = True
            cur_wl_ok = False
            cur_is_lavfi = False
        elif seen_ffmpeg:
            if t == "-protocol_whitelist" and i + 1 < len(toks):
                protos = {p.strip().lower() for p in toks[i + 1].split(",") if p.strip()}
                cur_wl_ok = bool(protos) and protos.issubset(allowed_protos)
                i += 1
            elif t == "-f" and i + 1 < len(toks):
                cur_is_lavfi = toks[i + 1] == "lavfi"
                i += 1
            elif t == "-i" and i + 1 < len(toks):
                checked_any = True
                if not cur_is_lavfi and not cur_wl_ok:
                    return False
                cur_wl_ok = False
                cur_is_lavfi = False
                i += 1
        i += 1
    return True if not checked_any else True


import os


def run_lint_cmd(cmd_text: str) -> dict[str, Any]:
    """Statically lint an FFmpeg command or filtergraph for verified production bugs and hazards."""
    findings: list[dict[str, Any]] = []
    text = cmd_text.strip()

    def add(code: str, severity: str, detail: str, fix: str) -> None:
        findings.append({"code": code, "severity": severity, "detail": detail, "fix": fix})

    # 1. subtitles= with shaping= (crashes FFmpeg 8.0.1; only ass= has shaping) — quote-aware!
    for opts in _extract_filter_blocks(text, "subtitles"):
        if re.search(r"(?:^|:)\s*shaping\s*=", opts):
            add(
                "SUBTITLES_SHAPING_CRASH",
                "blocker",
                "FFmpeg's `subtitles` filter has NO `shaping` option and crashes at init.",
                "Convert to ASS and use `ass=filename='...':shaping=complex` instead.",
            )
            break

    # 2. overlay alpha=auto (invalid) & Ticket #9750 premultiplied without format=rgb & missing eof_action
    for opts in _extract_filter_blocks(text, "overlay"):
        if not opts:
            add(
                "OVERLAY_DEFAULT_EOF_FREEZE",
                "high",
                "`overlay` defaults to `eof_action=repeat`, freezing the last overlay frame forever when shorter than the base video.",
                "Add `eof_action=pass:repeatlast=0` (or `shortest=1` for infinite loops).",
            )
            continue
        if re.search(r"\balpha\s*=\s*auto\b", opts):
            add(
                "OVERLAY_ALPHA_AUTO_INVALID",
                "blocker",
                "`overlay` `alpha` only accepts `straight` or `premultiplied` (not `auto`).",
                "Use `alpha=straight` (default) or `alpha=premultiplied` with `format=rgb`.",
            )
        if re.search(r"\balpha\s*=\s*premultiplied\b", opts) and not re.search(r"\bformat\s*=\s*(?:rgb|gbrp)", opts):
            add(
                "OVERLAY_TICKET_9750_LUMA_LIFT",
                "blocker",
                "`overlay=alpha=premultiplied` on default YUV420 adds +16 TV-range black lift across the base frame (FFmpeg Ticket #9750).",
                "Add `format=rgb` to `overlay` (or convert upstream with `format=rgba,unpremultiply=inplace=1`).",
            )
        if not re.search(r"\b(?:eof_action|shortest)\s*=", opts):
            add(
                "OVERLAY_DEFAULT_EOF_FREEZE",
                "high",
                "`overlay` defaults to `eof_action=repeat`, freezing the last overlay frame forever when shorter than the base video.",
                "Add `eof_action=pass:repeatlast=0` (or `shortest=1` for infinite loops).",
            )

    # 3. zoompan Trac #4298 (1x yuv420p jitter / infinite loop with -loop 1)
    if re.search(r"\bzoompan\s*=", text):
        if not re.search(r"format\s*=\s*(?:yuv444p|rgb24|rgba)", text):
            add(
                "ZOOMPAN_CHROMA_JITTER",
                "high",
                "`zoompan` on `yuv420p` suffers integer & chroma-subsampling wobble (FFmpeg Trac #4298).",
                "Pre-convert to `format=yuv444p` (or `rgb24`), upscale 4x + pre-crop to target AR before `zoompan`, then convert to `yuv420p` after.",
            )
        if re.search(r"-loop\s+1\b", text) and re.search(r"\bzoompan\b[^;]*\bd\s*=\s*(?:[2-9]|[1-9]\d+)", text):
            add(
                "ZOOMPAN_LOOP1_INFINITE",
                "blocker",
                "Combining `-loop 1` with `zoompan` `d > 1` multiplies every input frame by `d` indefinitely.",
                "Remove `-loop 1` when using `zoompan` on a still image (`d=N` generates all N frames).",
            )

    # 4. zscale without min=/rin= (verified rc=187 crash on untagged inputs)
    for m in re.finditer(r"\bzscale\s*=\s*([^,;\"'\]]+)", text):
        opts = m.group(1)
        if re.search(r"\b(?:m|matrix|t|transfer|p|primaries)\s*=", opts) and not re.search(r"\b(?:min|matrixin|tin|transferin|pin|primariesin)\s*=", opts):
            add(
                "ZSCALE_UNTAGGED_CRASH_RISK",
                "medium",
                "Bare `zscale=m=...` crashes (`rc=187`) on untagged video inputs (`color_space=unknown`).",
                "Specify input fallback defaults (`min=709:rin=limited` for HD or `min=smpte170m:rin=limited` for SD) whenever source tags may be unknown.",
            )

    # 5. Single-pass loudnorm or missing -ar 48000 (scoped per individual ffmpeg command!)
    for cmd_seg in _split_ffmpeg_commands(text):
        is_null_pass1 = bool(re.search(r"-f\s+null\b", cmd_seg))
        for opts in _extract_filter_blocks(cmd_seg, "loudnorm"):
            if not is_null_pass1:
                if "measured_I" not in opts or "linear=true" not in opts:
                    add(
                        "LOUDNORM_SINGLE_PASS",
                        "blocker",
                        "Single-pass `loudnorm` runs a 3s dynamic rider (pumping/level errors) and upsamples output to 192 kHz.",
                        "Run Pass 1 (`print_format=json` to `-f null -`), verify headroom, then run Pass 2 with `measured_I/TP/LRA/thresh/offset:linear=true` + `-ar 48000` (or Branch B static `volume` + 4x `alimiter`).",
                    )
                elif not re.search(r"-ar\s+48000\b", cmd_seg):
                    add(
                        "LOUDNORM_MISSING_AR_48K",
                        "high",
                        "`loudnorm` internally upsamples to 192 kHz; omitting `-ar 48000` can emit a 192 kHz output stream.",
                        "Add `-ar 48000` on the output.",
                    )

    # 6. amix missing normalize=0
    for m in re.finditer(r"\bamix\b([^,;\"'\]]*)", text):
        opts = m.group(1)
        if not re.search(r"\bnormalize\s*=\s*(?:0|false)\b", opts):
            add(
                "AMIX_NORMALIZE_DEFAULT",
                "blocker",
                "`amix` defaults to `normalize=1`, dividing dialogue volume by N inputs (-6 dB on 2 inputs) and surging when short SFX end.",
                "Add `:dropout_transition=0:normalize=0` to `amix`.",
            )

    # 7. alimiter missing level=disabled
    for m in re.finditer(r"\balimiter\b([^,;\"'\]]*)", text):
        opts = m.group(1)
        if not re.search(r"\blevel\s*=\s*(?:disabled|0|false)\b", opts):
            add(
                "ALIMITER_AUTO_LEVEL_TRAP",
                "blocker",
                "`alimiter` defaults to `level=true`, multiplying gain by `1/limit` right back to 0.0 dBFS and defeating your true-peak ceiling.",
                "Pass `level=disabled` and wrap `alimiter` in 4x oversampling (`aresample=192000,...,aresample=48000`).",
            )

    # 8. asetrate fractional expression (verified AV_OPT_TYPE_INT truncation)
    if re.search(r"\basetrate\s*=\s*[^,;\"'\]]*(?:\*|\.|1\+)", text):
        add(
            "ASETRATE_INT_TRUNCATION",
            "high",
            "`asetrate`'s `sample_rate` is an integer (`AV_OPT_TYPE_INT`), quantizing drift correction to 20.83 ppm steps at 48 kHz.",
            "Use floating-point resampling (`scipy`/`soxr` or `sox speed`) for sub-20 ppm clock-drift correction.",
        )

    # 9. Deprecated -vsync
    if re.search(r"(?:^|\s)-vsync\s+", text):
        add(
            "DEPRECATED_VSYNC_FLAG",
            "high",
            "`-vsync` is deprecated/removed in modern FFmpeg.",
            "Replace with per-output `-fps_mode:v:0 cfr` or `-fps_mode:v:0 passthrough` placed after `-i`.",
        )

    # 10. Lowercase v:0 cover-art trap
    if re.search(r"(?:-map\s+0:v:0|-select_streams\s+v:0)\b", text):
        add(
            "LOWERCASE_V0_COVER_ART_TRAP",
            "medium",
            "Lowercase `v:0` can select embedded MJPEG cover art (`attached_pic=1`) instead of the moving video stream.",
            "Use uppercase `0:V:0` / `-select_streams V:0`.",
        )

    # 11. -c copy with -ss/-t precision warning
    if re.search(r"-c(?::v)?\s+copy\b", text) and re.search(r"(?:^|\s)-ss\s+", text):
        add(
            "STREAM_COPY_NON_KEYFRAME_TRIM",
            "high",
            "Combining `-ss` with `-c copy` snaps cuts to keyframes, risking frozen opening GOPs and cumulative A/V drift.",
            "Re-encode cuts in CFR + PCM with 5-15 ms `hsin` audio fades, and encode AAC once at final mux.",
        )

    # 12. libx264/libx265 missing -pix_fmt yuv420p or -crf 0 / missing hvc1
    if re.search(r"-c:v\s+libx264\b", text) and not re.search(r"(?:-pix_fmt\s+yuv420p|format=yuv420p)\b", text):
        add(
            "MISSING_YUV420P_DELIVERY",
            "high",
            "`libx264` preserves `yuv444p`/`yuv422p`/10-bit inputs unless `yuv420p` is forced, breaking QuickTime, Safari, and mobile decoders.",
            "Explicitly set `-pix_fmt yuv420p` (or `format=yuv420p` at the end of `-vf`) for public SDR exports.",
        )
    if re.search(r"-c:v\s+libx265\b", text) and not re.search(r"-tag:v\s+hvc1\b", text):
        add(
            "HEVC_MISSING_HVC1_TAG",
            "high",
            "`libx265` defaults to `hev1` tag, which QuickTime Player and Safari reject.",
            "Add `-tag:v hvc1` for Apple/HLS compatibility.",
        )
    if re.search(r"-c:v\s+libx264\b", text) and re.search(r"-crf\s+0\b", text) and re.search(r"10le\b", text):
        add(
            "X264_10BIT_CRF0_LOSSY",
            "high",
            "`-crf 0` is NOT lossless on 10-bit `libx264`.",
            "Use `-qp 0` for lossless 10-bit `libx264`.",
        )

    # 13. delogo removed band= or zero border
    for m in re.finditer(r"\bdelogo\s*=\s*([^,;\"'\]]+)", text):
        opts = m.group(1)
        if re.search(r"\bband\s*=", opts):
            add("DELOGO_REMOVED_BAND_OPT", "blocker", "`delogo` `band=` option was removed in FFmpeg.", "Remove `band=` and enforce `1 <= x, 1 <= y, x+w <= W-1, y+h <= H-1`.")
        if re.search(r"\b(?:x|y)\s*=\s*0(?:\b|:)", opts):
            add("DELOGO_ZERO_BORDER_CRASH", "high", "`delogo` requires a 1-pixel border (`x >= 1, y >= 1`).", "Offset `x`/`y` by at least 1 pixel from frame edges.")

    # 14. Hardcoded boxblur on narrow yuv420p crops (handles both luma_radius= and lr= alias)
    for opts in _extract_filter_blocks(text, "boxblur"):
        if re.search(r"(?:^|:)(?:luma_radius=|lr=)?(?:[1-9]\d+)\b", opts) and "min(" not in opts:
            add(
                "BOXBLUR_HARDCODED_RADIUS_CRASH",
                "medium",
                "Hardcoded large `boxblur` radius crashes `yuv420p` on narrow crops (`cr > ch/2`), and blur NEVER safely redacts secrets.",
                "Use Tier-1 opaque `drawbox` for secrets, or chroma-safe `boxblur=lr='min(w,h)/4':lp=2:cr='min(cw,ch)/4':cp=2` for ambient UI.",
            )
            break

    # 15. Security: -safe 0 on concat, shell metacharacters, untrusted textfile=, per-input protocol_whitelist
    if re.search(r"-safe\s+0\b", text):
        add(
            "CONCAT_SAFE_ZERO",
            "blocker",
            "`-safe 0` disables FFmpeg concat demuxer path safety checks.",
            "Keep `-safe 1` (default) and stage inputs as safe relative alphanumeric aliases inside `<work-dir>`.",
        )
    if re.search(r"(?:\$\(|`|\|\s*(?:/bin/)?(?:ba)?sh\b|;\s*(?:rm|curl|wget|bash|sh)\b|&&\s*(?:rm|curl|wget|bash|sh)\b|\$\{IFS\})", text):
        add(
            "SHELL_INJECTION_METACHAR",
            "blocker",
            "Command contains shell-expansion/command-chaining metacharacters (`$()`, backticks, `| sh`, or `; rm`).",
            "Execute FFmpeg strictly via `subprocess.run(argv, shell=False)` with safe workspace aliases.",
        )
    for opts in _extract_filter_blocks(text, "drawtext"):
        if re.search(r"\btextfile\s*=", opts) and not re.search(r"\bexpansion\s*=\s*none\b", opts):
            add(
                "DRAWTEXT_EXPANSION_RISK",
                "high",
                "`drawtext` with `textfile=` evaluates `%{...}` expansions unless `expansion=none` is set.",
                "Add `expansion=none` when rendering untrusted text.",
            )
            break
    for cmd_seg in _split_ffmpeg_commands(text):
        if re.search(r"(?:^|\s)ffmpeg\b", cmd_seg) and " -i " in f" {cmd_seg} " and not _check_per_input_protocol_whitelist(cmd_seg):
            add(
                "MISSING_PROTOCOL_WHITELIST",
                "medium",
                "Command omits restrictive `-protocol_whitelist file` (or `file,pipe`) immediately before every non-lavfi `-i` input.",
                "Add `-protocol_whitelist file` (or `file,pipe`) immediately before each local `-i`.",
            )
            break

    # 16. Rotation no-op & transpose double-rotation
    if re.search(r"-metadata:s:v(?::0)?\s+rotate=0\b", text):
        add(
            "METADATA_ROTATE_NOOP",
            "high",
            "`-metadata:s:v rotate=0` is a silent no-op on modern FFmpeg (Display Matrix side data controls rotation).",
            "Pass `-display_rotation 0` before `-i` with `-c copy`, or transcode with default `-autorotate`.",
        )
    if re.search(r"\btranspose\s*=", text) and "-noautorotate" not in text:
        add(
            "TRANSPOSE_DOUBLE_ROTATION_RISK",
            "medium",
            "Using `transpose` without `-noautorotate` double-rotates clips that carry Display Matrix rotation.",
            "Omit `transpose` to let `-autorotate` bake upright, or explicitly pass `-noautorotate` before `-i`.",
        )

    # 17. aphasemeter angle=90 bug
    if re.search(r"\baphasemeter\b[^,;\"'\]]*\bangle\s*=\s*90\b", text):
        add(
            "APHASEMETER_ANGLE_90_FALSE_ALARM",
            "high",
            "`aphasemeter` `angle=90` flags normal uncorrelated wide stereo (`cos(90°)=0`), not phase inversion.",
            "Use `angle=170` (or `148` for `< -0.85` blocker) and match `out_phase_start:`.",
        )

    # 18. single-pass raw silencedetect -35dB warning
    if re.search(r"\bsilenceremove\b", text):
        add(
            "SILENCEREMOVE_AUDIO_ONLY_DESYNC",
            "high",
            "`silenceremove` edits audio only and causes severe A/V desync if paired with video.",
            "Cut video and audio together via aligned `trim`/`atrim` + `concat` from word timestamps.",
        )

    counts = {sev: sum(1 for f in findings if f["severity"] == sev) for sev in ("blocker", "high", "medium", "low")}
    return {
        "status": "BLOCKED" if counts["blocker"] > 0 else ("NEEDS_WORK" if counts["high"] > 0 else "OK"),
        "findings": findings,
        "counts": counts,
    }
