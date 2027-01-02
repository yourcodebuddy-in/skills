"""Shared zero-dependency path, git-worktree, UTF-8 BOM, and Markdown exfil safety helpers.

Canonical source: scripts/shared/_io_safety.py (synced into skills via
`node scripts/sync-shared.mjs`). Python 3 stdlib only.
"""

from __future__ import annotations

import re
from pathlib import Path

# Exfiltration / terminal-escape / BiDi spoofing patterns in rendered Markdown reports
MD_INLINE_IMG_EXFIL_RE = re.compile(
    r"!\[(?:\\.|[^\]\n]|\[[^\]]*\])*\]\(\s*<?(?:https?:)?//[^)\s>]+",
    re.I,
)
MD_REF_IMG_EXFIL_RE = re.compile(r"!\[(?:\\.|[^\]\n]|\[[^\]]*\])*\](?:\[[^\]]*\])?")
MD_REMOTE_REF_DEF_RE = re.compile(r"^\s*\[[^\]]+\]:\s*<?(?:https?:)?//", re.I)
HTML_EXFIL_TAG_RE = re.compile(
    r"<\s*(?:img|picture|source|iframe|script|link|object|embed|svg|meta|video|audio|style|base|form)\b",
    re.I,
)
OSC_ESCAPE_RE = re.compile(r"\x1b\]|\x9d")
BIDI_CONTROL_RE = re.compile(r"[\u202a-\u202e\u2066-\u2069]")


def safe_resolve_under(base_dir: Path, candidate: Path | str) -> Path:
    """Resolve candidate and raise ValueError if a symlink or `..` escapes base_dir."""
    root = base_dir.resolve()
    raw = Path(candidate)
    target = (root / raw).resolve() if not raw.is_absolute() else raw.resolve()
    try:
        target.relative_to(root)
    except ValueError as exc:
        raise ValueError(f"Path escapes base directory {root}: {candidate}") from exc
    return target


def resolve_git_dir(repo_root: Path) -> Path | None:
    """Return the actual .git directory for both normal repos and `git worktree`/submodule `.git` files."""
    dot_git = repo_root / ".git"
    if dot_git.is_dir():
        return dot_git.resolve()
    if dot_git.is_file():
        first = read_text_clean(dot_git).splitlines()
        if first and first[0].lower().startswith("gitdir:"):
            raw_dir = first[0].split(":", 1)[1].strip()
            if not raw_dir:
                return None
            p = Path(raw_dir)
            resolved = (repo_root / p).resolve() if not p.is_absolute() else p.resolve()
            return resolved if resolved.is_dir() else None
    return None


def read_text_clean(path: Path) -> str:
    """Read UTF-8 text safely with replacement and strip any leading UTF-8 BOM."""
    text = path.read_text(encoding="utf-8", errors="replace")
    return text.lstrip("\ufeff")


def md_code_span(text: str) -> str:
    """Wrap text safely in inline Markdown backticks per CommonMark §6.1 (single-line)."""
    clean = text.replace("\r\n", " ").replace("\n", " ").replace("\r", " ")
    if not clean:
        return ""
    runs = [len(m.group(0)) for m in re.finditer(r"`+", clean)]
    fence = "`" * (max(runs) + 1) if runs else "`"
    needs_pad = clean.startswith("`") or clean.endswith("`") or (
        (clean.startswith(" ") or clean.endswith(" ")) and bool(clean.strip())
    )
    pad = " " if needs_pad else ""
    return f"{fence}{pad}{clean}{pad}{fence}"


def md_escape_cell(text: str) -> str:
    """Escape pipes and collapse line breaks for Markdown table cells."""
    return text.replace("|", "\\|").replace("\r\n", " ").replace("\n", " ").replace("\r", " ")


def _is_escaped(line: str, pos: int) -> bool:
    bs = 0
    j = pos - 1
    while j >= 0 and line[j] == "\\":
        bs += 1
        j -= 1
    return (bs % 2) == 1


def _strip_inline_code_spans(line: str) -> str:
    """Mask CommonMark §6.1 inline code spans while preserving backslash-escaped backticks."""
    out: list[str] = []
    i = 0
    n = len(line)
    while i < n:
        if line[i] == "`" and not _is_escaped(line, i):
            j = i
            while j < n and line[j] == "`":
                j += 1
            tick_len = j - i
            # Search for a closing run of exact tick_len (backslashes do NOT escape inside code spans)
            k = j
            closed_at = -1
            while k < n:
                if line[k] == "`":
                    m = k
                    while m < n and line[m] == "`":
                        m += 1
                    if m - k == tick_len:
                        closed_at = m
                        break
                    k = m
                else:
                    k += 1
            if closed_at != -1:
                out.append(" ")
                i = closed_at
                continue
            # Unclosed backtick run is literal text, not a code span
            out.append(line[i:j])
            i = j
            continue
        out.append(line[i])
        i += 1
    return "".join(out)


def find_markdown_exfil(rendered_md: str) -> list[dict[str, str | int]]:
    """Scan rendered Markdown outside valid CommonMark fences for exfiltration, OSC escapes, or BiDi spoofing."""
    findings: list[dict[str, str | int]] = []
    in_fence = False
    fence_char = ""
    fence_len = 0

    for ln, raw in enumerate(rendered_md.splitlines(), start=1):
        # CommonMark §4.5: fenced code blocks allow at most 0-3 leading spaces (4+ is an indented code block)
        m_f = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", raw)
        if m_f:
            mk, info = m_f.group(1), m_f.group(2).strip()
            if not in_fence and not (mk[0] == "`" and "`" in info):
                in_fence, fence_char, fence_len = True, mk[0], len(mk)
                continue
            if in_fence and mk[0] == fence_char and len(mk) >= fence_len and not info:
                in_fence = False
                continue

        # OSC terminal escapes and BiDi overrides are dangerous even inside fenced code blocks
        if OSC_ESCAPE_RE.search(raw):
            findings.append({"line": ln, "code": "EXFIL_OSC_ESCAPE", "snippet": repr(raw[:80])})
        if BIDI_CONTROL_RE.search(raw):
            findings.append({"line": ln, "code": "EXFIL_BIDI_OVERRIDE", "snippet": repr(raw[:80])})

        if in_fence:
            continue

        outside_code = _strip_inline_code_spans(raw)
        if MD_INLINE_IMG_EXFIL_RE.search(outside_code):
            findings.append({"line": ln, "code": "EXFIL_REMOTE_IMAGE", "snippet": outside_code.strip()[:120]})
        elif MD_REF_IMG_EXFIL_RE.search(outside_code):
            findings.append({"line": ln, "code": "EXFIL_REF_IMAGE", "snippet": outside_code.strip()[:120]})
        if MD_REMOTE_REF_DEF_RE.search(outside_code):
            findings.append({"line": ln, "code": "EXFIL_REMOTE_REF_DEF", "snippet": outside_code.strip()[:120]})
        if HTML_EXFIL_TAG_RE.search(outside_code):
            findings.append({"line": ln, "code": "EXFIL_HTML_TAG", "snippet": outside_code.strip()[:120]})

    return findings
