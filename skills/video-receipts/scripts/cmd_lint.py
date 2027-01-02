"""Static preflight linter ('prove'-style) for raw FFmpeg commands and filtergraphs."""

from __future__ import annotations

import os
import re
import shlex
from typing import Any

_SCHEME_PREFIX_RE = re.compile(r"^([A-Za-z][A-Za-z0-9+.-]*):")
_WIN_DRIVE_RE = re.compile(r"^[A-Za-z]:[\\/]")
_SAFE_LOCAL_SCHEMES = {"file", "pipe", "fd"}
_FILTER_FLAGS = {
    "-vf", "-af", "-filter", "-filter:v", "-filter:a", "-filter:v:0", "-filter:a:0",
    "-filter_complex", "-lavfi",
}
_SAFE_CLEANUP_RM_RE = re.compile(r"^rm\s+(?:-f\s+)?[A-Za-z0-9._-]+(?:\s+[A-Za-z0-9._-]+)*$")
_ENV_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=.*$")
_WRAPPER_CMDS = {"env", "nice", "ionice", "time", "exec", "command"}


def _is_remote_or_unsafe_input(inp: str) -> bool:
    """Allowlist-based protocol check: block any FFmpeg input scheme outside {file, pipe, fd} or Windows drive letters."""
    s = inp.strip()
    if not s or _WIN_DRIVE_RE.match(s):
        return False
    m = _SCHEME_PREFIX_RE.match(s)
    if not m:
        return False
    return m.group(1).lower() not in _SAFE_LOCAL_SCHEMES


def _strip_shell_comments(text: str) -> str:
    """Join backslash-newline continuations (outside single quotes) and strip unquoted `#` comments preserving quote state across lines."""
    # Pass 1: join `\\\r?\n` outside single quotes (matches POSIX /bin/sh)
    unwrapped: list[str] = []
    in_sq = False
    in_dq = False
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\\" and not in_sq:
            if i + 1 < n and text[i + 1] == "\n":
                i += 2
                continue
            if i + 2 < n and text[i + 1] == "\r" and text[i + 2] == "\n":
                i += 3
                continue
            unwrapped.append(ch)
            if i + 1 < n:
                unwrapped.append(text[i + 1])
                i += 2
                continue
            i += 1
            continue
        if ch == "'" and not in_dq:
            in_sq = not in_sq
        elif ch == '"' and not in_sq:
            in_dq = not in_dq
        unwrapped.append(ch)
        i += 1
    src = "".join(unwrapped)

    # Pass 2: strip unquoted `# ...` comments to end-of-line while preserving multiline quote state
    out: list[str] = []
    in_sq = False
    in_dq = False
    esc = False
    i = 0
    n = len(src)
    while i < n:
        ch = src[i]
        if esc:
            out.append(ch)
            esc = False
            i += 1
            continue
        if ch == "\\" and not in_sq:
            out.append(ch)
            esc = True
            i += 1
            continue
        if ch == "'" and not in_dq:
            in_sq = not in_sq
            out.append(ch)
            i += 1
            continue
        if ch == '"' and not in_sq:
            in_dq = not in_dq
            out.append(ch)
            i += 1
            continue
        if ch == "#" and not in_sq and not in_dq:
            prev = src[i - 1] if i > 0 else "\n"
            if prev in " \t\n\r;&|(":
                while i < n and src[i] != "\n":
                    i += 1
                continue
        out.append(ch)
        i += 1
    return "".join(out)


def _split_ffmpeg_commands(text: str) -> list[str]:
    """Strip comments/continuations and split on unquoted newlines, &&, ||, ;, |, and &."""
    joined = _strip_shell_comments(text)
    segs: list[str] = []
    buf: list[str] = []
    in_sq = False
    in_dq = False
    esc = False
    i = 0
    n = len(joined)
    while i < n:
        ch = joined[i]
        if esc:
            buf.append(ch)
            esc = False
            i += 1
            continue
        if ch == "\\" and not in_sq:
            buf.append(ch)
            esc = True
            i += 1
            continue
        if ch == "'" and not in_dq:
            in_sq = not in_sq
            buf.append(ch)
            i += 1
            continue
        if ch == '"' and not in_sq:
            in_dq = not in_dq
            buf.append(ch)
            i += 1
            continue
        if not in_sq and not in_dq:
            if ch in ("\n", "\r", ";"):
                seg = "".join(buf).strip()
                if seg:
                    segs.append(seg)
                buf = []
                i += 1
                continue
            if joined[i:i + 2] in ("&&", "||"):
                seg = "".join(buf).strip()
                if seg:
                    segs.append(seg)
                buf = []
                i += 2
                continue
            if ch in ("|", "&"):
                seg = "".join(buf).strip()
                if seg:
                    segs.append(seg)
                buf = []
                i += 1
                continue
        buf.append(ch)
        i += 1
    tail = "".join(buf).strip()
    if tail:
        segs.append(tail)
    return segs


def _find_ffmpeg_token_idx(toks: list[str]) -> int | None:
    """Return index of ffmpeg/ffprobe executable skipping leading subshell parens, VAR=val assignments, and wrappers."""
    i = 0
    n = len(toks)
    while i < n:
        t = toks[i].lstrip("(").rstrip(")")
        if not t:
            i += 1
            continue
        if _ENV_ASSIGN_RE.match(t):
            i += 1
            continue
        base = os.path.basename(t)
        if base in ("ffmpeg", "ffprobe"):
            return i
        if base in _WRAPPER_CMDS:
            i += 1
            continue
        if base == "timeout":
            i += 1
            # Skip timeout flags and duration argument
            while i < n and toks[i].startswith("-"):
                i += 1
            if i < n:
                i += 1
            continue
        break
    return None


def _extract_filtergraphs_from_cmd(cmd_seg: str) -> tuple[list[str], list[str] | None, bool]:
    """Return (filtergraph_strings, tokens_or_None, is_ffmpeg_cmd) for a single command segment."""
    clean_seg = cmd_seg.strip()
    # Strip balanced outer subshell parens `( ffmpeg ... )`
    while clean_seg.startswith("(") and clean_seg.endswith(")"):
        clean_seg = clean_seg[1:-1].strip()
    try:
        toks = shlex.split(clean_seg)
    except ValueError:
        toks = None

    if toks:
        # Strip stray leading '(' or trailing ')' attached to boundary tokens from subshell segments
        norm_toks = [t.lstrip("(") if idx == 0 else t for idx, t in enumerate(toks)]
        if norm_toks:
            norm_toks[-1] = norm_toks[-1].rstrip(")")
        ff_idx = _find_ffmpeg_token_idx(norm_toks)
        if ff_idx is None:
            return [clean_seg], norm_toks, False
        graphs: list[str] = []
        i = ff_idx + 1
        while i < len(norm_toks):
            t = norm_toks[i]
            if (
                t in _FILTER_FLAGS
                or (t.startswith(("-filter:", "-filter_complex")) and not t.startswith(("-filter_complex_script", "-filter_script")))
            ):
                if i + 1 < len(norm_toks):
                    graphs.append(norm_toks[i + 1])
                    i += 2
                    continue
            i += 1
        return graphs, norm_toks, True

    # Fallback when quotes are unbalanced
    is_ff = bool(re.search(r"(?:^|[\s(])(?:[\w./-]*/)?(?:ffmpeg|ffprobe)\b", clean_seg))
    return [clean_seg], None, is_ff


def _quote_mask(text: str) -> list[bool]:
    """Return boolean list where mask[i] is True iff index i lies inside single or double quotes."""
    n = len(text)
    mask = [False] * n
    in_sq = False
    in_dq = False
    esc = False
    for i, ch in enumerate(text):
        if esc:
            mask[i] = in_sq or in_dq
            esc = False
            continue
        if ch == "\\" and not in_sq:
            mask[i] = in_sq or in_dq
            esc = True
            continue
        if ch == "'" and not in_dq:
            in_sq = not in_sq
            mask[i] = True
            continue
        if ch == '"' and not in_sq:
            in_dq = not in_dq
            mask[i] = True
            continue
        mask[i] = in_sq or in_dq
    return mask


def _split_unquoted(text: str, sep: str) -> list[str]:
    parts: list[str] = []
    buf: list[str] = []
    in_sq = False
    in_dq = False
    esc = False
    for ch in text:
        if esc:
            buf.append(ch)
            esc = False
            continue
        if ch == "\\" and not in_sq:
            buf.append(ch)
            esc = True
            continue
        if ch == "'" and not in_dq:
            in_sq = not in_sq
            buf.append(ch)
            continue
        if ch == '"' and not in_sq:
            in_dq = not in_dq
            buf.append(ch)
            continue
        if ch == sep and not in_sq and not in_dq:
            parts.append("".join(buf))
            buf = []
            continue
        buf.append(ch)
    parts.append("".join(buf))
    return parts


def _extract_filter_blocks(graph_text: str, name: str) -> list[str]:
    """Extract filter option strings for `<name>[@instance]=...` (or bare `<name>[@instance]`), skipping quoted text & [labels]."""
    blocks: list[str] = []
    qmask = _quote_mask(graph_text)
    pat = re.compile(rf"(?<![A-Za-z0-9_\[]){re.escape(name)}(?:@[A-Za-z0-9_-]+)?(?=\s*[=,;\[\s]|$)")
    n = len(graph_text)
    for m in pat.finditer(graph_text):
        if m.start() < n and qmask[m.start()]:
            continue
        end_idx = m.end()
        if end_idx < n and graph_text[end_idx] == "]":
            continue
        i = end_idx
        while i < n and graph_text[i] in " \t":
            i += 1
        if i >= n or graph_text[i] != "=":
            blocks.append("")
            continue
        i += 1
        start = i
        in_sq = False
        in_dq = False
        esc = False
        while i < n:
            ch = graph_text[i]
            if esc:
                esc = False
                i += 1
                continue
            if ch == "\\" and not in_sq:
                esc = True
                i += 1
                continue
            if ch == "'" and not in_dq:
                in_sq = not in_sq
                i += 1
                continue
            if ch == '"' and not in_sq:
                in_dq = not in_dq
                i += 1
                continue
            if not in_sq and not in_dq and ch in (",", ";", "]", "\n"):
                break
            i += 1
        blocks.append(graph_text[start:i])
    return blocks


def _effective_video_codec(toks: list[str] | None, cmd_seg: str) -> str | None:
    """Resolve effective output video codec after the last `-i` (respecting `-c copy -c:v libx264` overrides)."""
    if not toks:
        return None
    last_i = -1
    for idx, t in enumerate(toks):
        if t == "-i":
            last_i = idx
    start = last_i + 2 if last_i >= 0 else 0
    vcodec: str | None = None
    i = start
    while i < len(toks):
        t = toks[i]
        if t in ("-c", "-codec", "-c:v", "-c:v:0", "-codec:v", "-vcodec") and i + 1 < len(toks):
            vcodec = toks[i + 1]
            i += 2
            continue
        i += 1
    return vcodec


def _inspect_inputs(cmd_seg: str, toks: list[str] | None) -> dict[str, Any]:
    """Inspect `-i` inputs for per-input -protocol_whitelist, -format_whitelist, remote URLs, lavfi movie=, and WebM alpha."""
    info: dict[str, Any] = {
        "has_non_lavfi_input": False,
        "missing_proto_wl": False,
        "missing_fmt_wl": False,
        "remote_urls": [],
        "lavfi_remote": [],
        "webm_without_vp9_dec": False,
    }
    if not toks:
        for m in re.finditer(r"(?:^|\s)-i\s+['\"]?([^\s'\"]+)", cmd_seg):
            inp = m.group(1)
            info["has_non_lavfi_input"] = True
            if _is_remote_or_unsafe_input(inp):
                info["remote_urls"].append(inp)
        if info["has_non_lavfi_input"]:
            if not re.search(r"-protocol_whitelist\s+(?:file|file,pipe|pipe,file|file,pipe,fd)\b", cmd_seg):
                info["missing_proto_wl"] = True
            if not re.search(r"-format_whitelist\s+\S+", cmd_seg):
                info["missing_fmt_wl"] = True
        return info

    allowed_protos = {"file", "pipe", "fd"}
    ff_idx = _find_ffmpeg_token_idx(toks)
    if ff_idx is None:
        return info
    cur_wl_ok = False
    cur_fmt_wl = False
    cur_is_lavfi = False
    cur_vdec: str | None = None
    i = ff_idx + 1
    while i < len(toks):
        t = toks[i]
        if t == "-protocol_whitelist" and i + 1 < len(toks):
            protos = {p.strip().lower() for p in toks[i + 1].split(",") if p.strip()}
            cur_wl_ok = bool(protos) and protos.issubset(allowed_protos)
            i += 1
        elif t == "-format_whitelist" and i + 1 < len(toks):
            cur_fmt_wl = bool(toks[i + 1].strip())
            i += 1
        elif t == "-f" and i + 1 < len(toks):
            cur_is_lavfi = toks[i + 1] == "lavfi"
            i += 1
        elif t in ("-c:v", "-c:v:0", "-codec:v", "-vcodec") and i + 1 < len(toks):
            cur_vdec = toks[i + 1]
            i += 1
        elif t == "-i" and i + 1 < len(toks):
            inp = toks[i + 1]
            if cur_is_lavfi:
                for mv_opts in _extract_filter_blocks(inp, "movie") + _extract_filter_blocks(inp, "amovie"):
                    clean_mv = mv_opts.replace("\\:", ":").strip("'\"")
                    if "://" in clean_mv or _is_remote_or_unsafe_input(clean_mv.split(":", 1)[0] + ":"):
                        info["lavfi_remote"].append(inp)
            else:
                info["has_non_lavfi_input"] = True
                if _is_remote_or_unsafe_input(inp):
                    info["remote_urls"].append(inp)
                if not cur_wl_ok:
                    info["missing_proto_wl"] = True
                if not cur_fmt_wl:
                    info["missing_fmt_wl"] = True
                if inp.lower().endswith(".webm") and cur_vdec not in ("libvpx-vp9", "libvpx"):
                    info["webm_without_vp9_dec"] = True
            cur_wl_ok = False
            cur_fmt_wl = False
            cur_is_lavfi = False
            cur_vdec = None
            i += 1
        i += 1
    return info


def run_lint_cmd(cmd_text: str) -> dict[str, Any]:
    """Statically lint an FFmpeg command or filtergraph for verified production bugs and hazards."""
    findings: list[dict[str, Any]] = []
    seen_codes: set[str] = set()
    cleaned_full = _strip_shell_comments(cmd_text).strip()
    if not cleaned_full:
        return {"status": "OK", "findings": [], "counts": {"blocker": 0, "high": 0, "medium": 0, "low": 0}}

    def add(code: str, severity: str, detail: str, fix: str) -> None:
        if code in seen_codes:
            return
        seen_codes.add(code)
        findings.append({"code": code, "severity": severity, "detail": detail, "fix": fix})

    # Shell injection / dangerous chaining check on comment-stripped text (exempt benign temp-file `rm -f foo.mp4`)
    if re.search(r"(?:\$\(|`|\|\s*(?:/bin/)?(?:ba)?sh\b|\$\{IFS\})", cleaned_full):
        add(
            "SHELL_INJECTION_METACHAR",
            "blocker",
            "Command contains shell-expansion/pipe-to-shell metacharacters (`$()`, backticks, `| sh`, or `${IFS}`).",
            "Execute FFmpeg strictly via `subprocess.run(argv, shell=False)` with safe workspace aliases.",
        )

    cmd_segments = _split_ffmpeg_commands(cmd_text)
    for cmd_seg in cmd_segments:
        # Check dangerous chained non-ffmpeg commands (e.g. curl/wget/sh/rm -rf), exempting simple temp cleanup `rm -f local.tmp`
        if re.match(r"^(?:curl|wget|bash|sh|zsh|nc|python3?|perl|ruby)\b", cmd_seg):
            add(
                "SHELL_INJECTION_METACHAR",
                "blocker",
                f"Command script chains external shell command: {cmd_seg[:80]!r}",
                "Execute FFmpeg strictly via `subprocess.run(argv, shell=False)` without chained shell/network commands.",
            )
            continue
        if re.match(r"^rm\b", cmd_seg) and not _SAFE_CLEANUP_RM_RE.match(cmd_seg):
            add(
                "SHELL_INJECTION_METACHAR",
                "blocker",
                f"Command script chains unsafe `rm` command: {cmd_seg[:80]!r}",
                "Avoid destructive shell `rm` chains; clean temp files safely via Python inside `<work-dir>`.",
            )
            continue

        graphs, toks, is_ff = _extract_filtergraphs_from_cmd(cmd_seg)
        joined_graphs = "\n".join(graphs)

        # 1. subtitles= with shaping= (crashes FFmpeg; only ass= has shaping) — quote & @instance aware!
        for g in graphs:
            for opts in _extract_filter_blocks(g, "subtitles"):
                if re.search(r"(?:^|:)\s*shaping\s*=", opts):
                    add(
                        "SUBTITLES_SHAPING_CRASH",
                        "blocker",
                        "FFmpeg's `subtitles` filter has NO `shaping` option and crashes at init.",
                        "Convert to ASS and use `ass=filename='...':shaping=complex` instead.",
                    )

        # 2. overlay alpha=auto, Ticket #9750 premultiplied without format=rgb, & missing eof_action
        has_overlay = False
        for g in graphs:
            for opts in _extract_filter_blocks(g, "overlay"):
                has_overlay = True
                if not opts:
                    add(
                        "OVERLAY_DEFAULT_EOF_FREEZE",
                        "high",
                        "`overlay` defaults to `eof_action=repeat`, freezing the last overlay frame forever when shorter than the base video.",
                        "Add `eof_action=pass:repeatlast=0` (or `shortest=1` for infinite loops).",
                    )
                    continue
                if re.search(r"\balpha\s*=\s*['\"]?auto['\"]?\b", opts):
                    add(
                        "OVERLAY_ALPHA_AUTO_INVALID",
                        "blocker",
                        "`overlay` `alpha` only accepts `straight` or `premultiplied` (not `auto`).",
                        "Use `alpha=straight` (default) or `alpha=premultiplied` with `format=rgb`.",
                    )
                if re.search(r"\balpha\s*=\s*['\"]?premultiplied['\"]?\b", opts) and not re.search(r"\bformat\s*=\s*['\"]?(?:rgb|gbrp)", opts):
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

        # 3. zoompan Trac #4298 (per-chain check: every zoompan must have format=yuv444p|rgb24|rgba after any scale or yuv420p)
        for g in graphs:
            for chain in _split_unquoted(g, ";"):
                zp_blocks = _extract_filter_blocks(chain, "zoompan")
                if not zp_blocks:
                    continue
                qmask_c = _quote_mask(chain)
                for zm in re.finditer(r"(?<![A-Za-z0-9_\[])zoompan(?:@[A-Za-z0-9_-]+)?(?=\s*[=,;\[\s]|$)", chain):
                    if zm.start() < len(chain) and qmask_c[zm.start()]:
                        continue
                    pre_zp = chain[:zm.start()]
                    last_good = max((m.end() for m in re.finditer(r"format\s*=\s*['\"]?(?:yuv444p|rgb24|rgba)\b", pre_zp)), default=-1)
                    last_bad = max((m.end() for m in re.finditer(r"format\s*=\s*['\"]?yuv420p\b", pre_zp)), default=-1)
                    last_scale = max((m.end() for m in re.finditer(r"\bscale(?:@[A-Za-z0-9_-]+)?\s*=", pre_zp)), default=-1)
                    # If zoompan chain starts from a named label (e.g. [z]zoompan), check if label came from an upstream yuv444p chain
                    if last_good < 0:
                        lbl_m = re.match(r"^\s*\[([A-Za-z0-9_-]+)\]", pre_zp)
                        if lbl_m and re.search(rf"format\s*=\s*['\"]?(?:yuv444p|rgb24|rgba)\b[^;]*\[{re.escape(lbl_m.group(1))}\]", g):
                            last_good = 0
                    if last_good < 0 or last_scale > last_good or last_bad > last_good:
                        add(
                            "ZOOMPAN_CHROMA_JITTER",
                            "high",
                            "`zoompan` runs in `yuv420p` (or `scale` collapses upstream `yuv444p` back to `yuv420p`), causing 2-px chroma wobble (FFmpeg Trac #4298).",
                            "Place `format=yuv444p` (or `rgb24`) AFTER `scale`/`crop` and immediately BEFORE `zoompan`, then convert to `yuv420p` after.",
                        )
                if re.search(r"-loop\s+1\b", cmd_seg) and any(re.search(r"(?:^|:)\s*d\s*=\s*['\"]?(?:[2-9]|[1-9]\d+)", b) for b in zp_blocks):
                    add(
                        "ZOOMPAN_LOOP1_INFINITE",
                        "blocker",
                        "Combining `-loop 1` with `zoompan` `d > 1` multiplies every input frame by `d` indefinitely.",
                        "Remove `-loop 1` when using `zoompan` on a still image (`d=N` generates all N frames).",
                    )

        # 4. zscale without min=/rin= (quote & @instance aware)
        for g in graphs:
            for opts in _extract_filter_blocks(g, "zscale"):
                if re.search(r"(?:^|:)\s*(?:m|matrix|t|transfer|p|primaries)\s*=", opts) and not re.search(r"(?:^|:)\s*(?:min|matrixin|tin|transferin|pin|primariesin)\s*=", opts):
                    add(
                        "ZSCALE_UNTAGGED_CRASH_RISK",
                        "medium",
                        "Bare `zscale=m=...` crashes (`rc=187`) on untagged video inputs (`color_space=unknown`).",
                        "Specify input fallback defaults (`min=709:rin=limited` for HD or `min=smpte170m:rin=limited` for SD) whenever source tags may be unknown.",
                    )

        # 5. Single-pass loudnorm, missing -ar 48000, and mono loudnorm missing dual_mono=true
        is_null_pass1 = bool(re.search(r"-f\s+null\b", cmd_seg))
        is_mono_cmd = bool(re.search(r"-ac\s+1\b", cmd_seg))
        for g in graphs:
            for opts in _extract_filter_blocks(g, "loudnorm"):
                if not is_null_pass1:
                    if "measured_I" not in opts or not re.search(r"\blinear\s*=\s*['\"]?(?:true|1)['\"]?\b", opts):
                        add(
                            "LOUDNORM_SINGLE_PASS",
                            "blocker",
                            "Single-pass `loudnorm` runs a 3s dynamic rider (pumping/level errors) and upsamples output to 192 kHz.",
                            "Run Pass 1 (`print_format=json` to `-f null -`), verify headroom, then run Pass 2 with `measured_I/TP/LRA/thresh/offset:linear=true` + `-ar 48000` (or Branch B static `volume` + 4x `alimiter`).",
                        )
                    elif is_ff and not re.search(r"-ar\s+48000\b", cmd_seg):
                        add(
                            "LOUDNORM_MISSING_AR_48K",
                            "high",
                            "`loudnorm` internally upsamples to 192 kHz; omitting `-ar 48000` can emit a 192 kHz output stream.",
                            "Add `-ar 48000` on the output.",
                        )
                if is_mono_cmd and not re.search(r"\bdual_mono\s*=\s*['\"]?(?:true|1)['\"]?\b", opts):
                    add(
                        "LOUDNORM_MONO_MISSING_DUAL_MONO",
                        "high",
                        "Mono `-ac 1` `loudnorm` without `dual_mono=true` renders +3.01 LU louder than dual-mono EBU R128 verification.",
                        "Add `:dual_mono=true` to both Pass 1 and Pass 2 `loudnorm` on mono streams.",
                    )

        # 6. amix missing normalize=0
        for g in graphs:
            for opts in _extract_filter_blocks(g, "amix"):
                if not re.search(r"\bnormalize\s*=\s*['\"]?(?:0|false)['\"]?\b", opts):
                    add(
                        "AMIX_NORMALIZE_DEFAULT",
                        "blocker",
                        "`amix` defaults to `normalize=1`, dividing dialogue volume by N inputs (-6 dB on 2 inputs) and surging when short SFX end.",
                        "Add `:dropout_transition=0:normalize=0` to `amix`.",
                    )

        # 7. alimiter missing level=disabled
        for g in graphs:
            for opts in _extract_filter_blocks(g, "alimiter"):
                if not re.search(r"\blevel\s*=\s*['\"]?(?:disabled|0|false)['\"]?\b", opts):
                    add(
                        "ALIMITER_AUTO_LEVEL_TRAP",
                        "blocker",
                        "`alimiter` defaults to `level=true`, multiplying gain by `1/limit` right back to 0.0 dBFS and defeating your true-peak ceiling.",
                        "Pass `level=disabled` and wrap `alimiter` in 4x oversampling (`aresample=192000,...,aresample=48000`).",
                    )

        # 8. asetrate fractional expression (verified AV_OPT_TYPE_INT truncation)
        for g in graphs:
            for opts in _extract_filter_blocks(g, "asetrate"):
                if re.search(r"(?:\*|\.|1\+)", opts):
                    add(
                        "ASETRATE_INT_TRUNCATION",
                        "high",
                        "`asetrate`'s `sample_rate` is an integer (`AV_OPT_TYPE_INT`), quantizing drift correction to 20.83 ppm steps at 48 kHz.",
                        "Use floating-point resampling (`scipy`/`soxr` or `sox speed`) for sub-20 ppm clock-drift correction.",
                    )

        # 9. Deprecated -vsync
        if re.search(r"(?:^|\s)-vsync\s+", cmd_seg):
            add(
                "DEPRECATED_VSYNC_FLAG",
                "high",
                "`-vsync` is deprecated/removed in modern FFmpeg.",
                "Replace with per-output `-fps_mode:v:0 cfr` or `-fps_mode:v:0 passthrough` placed after `-i`.",
            )

        # 10. Lowercase v:0 cover-art trap
        if re.search(r"(?:-map\s+0:v:0|-select_streams\s+v:0)\b", cmd_seg):
            add(
                "LOWERCASE_V0_COVER_ART_TRAP",
                "medium",
                "Lowercase `v:0` can select embedded MJPEG cover art (`attached_pic=1`) instead of the moving video stream.",
                "Use uppercase `0:V:0` / `-select_streams V:0`.",
            )

        # 11. -c copy with -ss/-t precision warning, and effective -c:v copy + video filter crash
        eff_vc = _effective_video_codec(toks, cmd_seg)
        has_v_copy = (eff_vc == "copy") if eff_vc is not None else bool(re.search(r"(?:-c(?::v(?::0)?)?|-codec:v|-vcodec)\s+copy\b", cmd_seg))
        if has_v_copy and re.search(r"(?:^|\s)-ss\s+", cmd_seg):
            add(
                "STREAM_COPY_NON_KEYFRAME_TRIM",
                "high",
                "Combining `-ss` with `-c copy` snaps cuts to keyframes, risking frozen opening GOPs and cumulative A/V drift.",
                "Re-encode cuts in CFR + PCM with 5-15 ms `hsin` audio fades, and encode AAC once at final mux.",
            )
        if has_v_copy and re.search(r"(?:^|\s)(?:-vf|-filter:v(?::0)?)\s+", cmd_seg):
            add(
                "STREAM_COPY_WITH_FILTER_CRASH",
                "blocker",
                "Combining `-c:v copy` with `-vf`/`-filter:v` is illegal and crashes FFmpeg at init.",
                "Remove `-c:v copy` and re-encode with `-c:v libx264 -pix_fmt yuv420p` whenever filtering video.",
            )

        # 12. libx264/libx265 missing -pix_fmt yuv420p or -crf 0 / missing hvc1 (supports -c:v:0 / -vcodec, strict yuv420p boundary)
        if re.search(r"(?:-c:v(?::0)?|-codec:v|-vcodec)\s+libx264\b", cmd_seg):
            if not re.search(r"(?:-pix_fmt\s+yuv420p\b|format\s*=\s*['\"]?yuv420p\b)", cmd_seg):
                add(
                    "MISSING_YUV420P_DELIVERY",
                    "high",
                    "`libx264` preserves `yuv444p`/`yuv422p`/10-bit inputs unless `yuv420p` is forced, breaking QuickTime, Safari, and mobile decoders.",
                    "Explicitly set `-pix_fmt yuv420p` (or `format=yuv420p` at the end of `-vf`) for public SDR exports.",
                )
            if re.search(r"-crf\s+0\b", cmd_seg) and re.search(r"10le\b", cmd_seg):
                add(
                    "X264_10BIT_CRF0_LOSSY",
                    "high",
                    "`-crf 0` is NOT lossless on 10-bit `libx264`.",
                    "Use `-qp 0` for lossless 10-bit `libx264`.",
                )
        if re.search(r"(?:-c:v(?::0)?|-codec:v|-vcodec)\s+libx265\b", cmd_seg) and not re.search(r"-tag:v(?::0)?\s+hvc1\b", cmd_seg):
            add(
                "HEVC_MISSING_HVC1_TAG",
                "high",
                "`libx265` defaults to `hev1` tag, which QuickTime Player and Safari reject.",
                "Add `-tag:v hvc1` for Apple/HLS compatibility.",
            )

        # 13. delogo removed band= or zero border (quote & @instance aware)
        for g in graphs:
            for opts in _extract_filter_blocks(g, "delogo"):
                if re.search(r"\bband\s*=", opts):
                    add("DELOGO_REMOVED_BAND_OPT", "blocker", "`delogo` `band=` option was removed in FFmpeg.", "Remove `band=` and enforce `1 <= x, 1 <= y, x+w <= W-1, y+h <= H-1`.")
                if re.search(r"\b(?:x|y)\s*=\s*['\"]?0['\"]?(?:\b|:)", opts):
                    add("DELOGO_ZERO_BORDER_CRASH", "high", "`delogo` requires a 1-pixel border (`x >= 1, y >= 1`).", "Offset `x`/`y` by at least 1 pixel from frame edges.")

        # 14. Hardcoded boxblur on narrow yuv420p crops
        for g in graphs:
            for opts in _extract_filter_blocks(g, "boxblur"):
                if re.search(r"(?:^|:)(?:luma_radius=|lr=)?['\"]?(?:[1-9]\d+)['\"]?\b", opts) and "min(" not in opts:
                    add(
                        "BOXBLUR_HARDCODED_RADIUS_CRASH",
                        "medium",
                        "Hardcoded large `boxblur` radius crashes `yuv420p` on narrow crops (`cr > ch/2`), and blur NEVER safely redacts secrets.",
                        "Use Tier-1 opaque `drawbox` for secrets, or chroma-safe `boxblur=lr='min(w,h)/4':lp=2:cr='min(cw,ch)/4':cp=2` for ambient UI.",
                    )

        # 15. Security: -safe 0 on concat, drawtext textfile=, external filter scripts, inline movie= SSRF, per-input whitelists
        if re.search(r"-safe\s+0\b", cmd_seg):
            add(
                "CONCAT_SAFE_ZERO",
                "blocker",
                "`-safe 0` disables FFmpeg concat demuxer path safety checks.",
                "Keep `-safe 1` (default) and stage inputs as safe relative alphanumeric aliases inside `<work-dir>`.",
            )
        if re.search(r"(?:^|\s)-(?:/filter_complex|/vf|/af|/filter(?::[va])?|filter_complex_script|filter_script(?::[va])?)\s+", cmd_seg):
            add(
                "UNAUDITED_FILTER_SCRIPT_FILE",
                "medium",
                "External filtergraph script (`-/filter_complex` / `-filter_complex_script`) was not inlined; lint the referenced script directly before running.",
                "Run `video.py lint-cmd --file <filter_script>` on the external filtergraph file.",
            )
        for g in graphs:
            for mv_opts in _extract_filter_blocks(g, "movie") + _extract_filter_blocks(g, "amovie"):
                clean_mv = mv_opts.replace("\\:", ":").strip("'\"")
                if "://" in clean_mv or _is_remote_or_unsafe_input(clean_mv.split(":", 1)[0] + ":"):
                    add(
                        "LAVFI_MOVIE_REMOTE_SSRF",
                        "blocker",
                        "Filtergraph `movie=`/`amovie=` references a remote/unsafe URL scheme, bypassing `-i` protocol checks.",
                        "Stage local media and pass via `-protocol_whitelist file -i <local_file>` instead of remote `movie=` URLs.",
                    )
            for opts in _extract_filter_blocks(g, "drawtext"):
                if re.search(r"\btextfile\s*=", opts) and not re.search(r"\bexpansion\s*=\s*['\"]?none['\"]?\b", opts):
                    add(
                        "DRAWTEXT_EXPANSION_RISK",
                        "high",
                        "`drawtext` with `textfile=` evaluates `%{...}` expansions unless `expansion=none` is set.",
                        "Add `expansion=none` when rendering untrusted text.",
                    )
        if is_ff:
            in_info = _inspect_inputs(cmd_seg, toks)
            if in_info["remote_urls"]:
                add(
                    "REMOTE_INPUT_URL_SSRF",
                    "blocker",
                    f"FFmpeg input uses a remote/network URL scheme ({in_info['remote_urls'][0][:80]!r}); SSRF / local-file exfil risk.",
                    "Download explicitly via approved fetch, verify file magic, and invoke FFmpeg with `-protocol_whitelist file` on local files only.",
                )
            if in_info["lavfi_remote"]:
                add(
                    "LAVFI_MOVIE_REMOTE_SSRF",
                    "blocker",
                    "lavfi `movie=`/`amovie=` filter references a remote URL, bypassing standard `-i` protocol checks.",
                    "Use local staged files with `-protocol_whitelist file` instead of remote `lavfi` movie URLs.",
                )
            if in_info["missing_proto_wl"]:
                add(
                    "MISSING_PROTOCOL_WHITELIST",
                    "high" if in_info["remote_urls"] else "medium",
                    "Command omits restrictive `-protocol_whitelist file` (or `file,pipe,fd`) immediately before every non-lavfi `-i` input.",
                    "Add `-protocol_whitelist file` (or `file,pipe,fd` for stdin) immediately before each local `-i`.",
                )
            if in_info["webm_without_vp9_dec"] and (has_overlay or re.search(r"\b(?:rgba|yuva|unpremultiply)\b", joined_graphs)):
                add(
                    "WEBM_ALPHA_DECODER_MISSING",
                    "high",
                    "WebM VP9 alpha input lacks `-c:v libvpx-vp9` before `-i`; FFmpeg's default `vp9` decoder silently drops the alpha plane.",
                    "Place `-c:v libvpx-vp9` immediately before `-i <overlay.webm>`.",
                )

        # 16. Rotation no-op & transpose double-rotation
        if re.search(r"-metadata:s:v(?::0)?\s+rotate=0\b", cmd_seg):
            add(
                "METADATA_ROTATE_NOOP",
                "high",
                "`-metadata:s:v rotate=0` is a silent no-op on modern FFmpeg (Display Matrix side data controls rotation).",
                "Pass `-display_rotation 0` before `-i` with `-c copy`, or transcode with default `-autorotate`.",
            )
        for g in graphs:
            if _extract_filter_blocks(g, "transpose") and "-noautorotate" not in cmd_seg:
                add(
                    "TRANSPOSE_DOUBLE_ROTATION_RISK",
                    "medium",
                    "Using `transpose` without `-noautorotate` double-rotates clips that carry Display Matrix rotation.",
                    "Omit `transpose` to let `-autorotate` bake upright, or explicitly pass `-noautorotate` before `-i`.",
                )

        # 17. aphasemeter angle=90 bug
        for g in graphs:
            for opts in _extract_filter_blocks(g, "aphasemeter"):
                if re.search(r"\bangle\s*=\s*['\"]?90['\"]?\b", opts):
                    add(
                        "APHASEMETER_ANGLE_90_FALSE_ALARM",
                        "high",
                        "`aphasemeter` `angle=90` flags normal uncorrelated wide stereo (`cos(90°)=0`), not phase inversion.",
                        "Use `angle=170` (or `148` for `< -0.85` blocker) and match `out_phase_start:`.",
                    )

        # 18. silenceremove audio-only desync
        for g in graphs:
            if _extract_filter_blocks(g, "silenceremove"):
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
