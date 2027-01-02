#!/usr/bin/env python3
"""Unit, security, scale/ReDoS, ledger-contract, and shift-left negative-proof tests.

Covers:
1. scripts/shared/_net_safety.py (IPv4/IPv6/NAT64 SSRF, hop-by-hop redirects,
   cross-origin header stripping, duplicate response header preservation)
2. scripts/shared/_io_safety.py (symlink escapes, git worktree .git files, BOM,
   CommonMark backtick wrapping, Markdown/HTML/OSC/BiDi exfil detection)
3. evals/_shared/ledger_contract.py against writing-receipts ledger_report.py
4. Linear-time / ReDoS scale smoke test on large & pathological inputs
5. Shift-left negative proofs: verifies scripts/check-skills.mjs fails on every
   enforced defect class in an isolated temporary repository.
"""

from __future__ import annotations

import http.server
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
from pathlib import Path

sys.dont_write_bytecode = True

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts" / "shared"))
sys.path.insert(0, str(REPO_ROOT / "evals" / "_shared"))

import _io_safety  # noqa: E402
import _net_safety  # noqa: E402
import ledger_contract  # noqa: E402


# ---------------------------------------------------------------------------
# 1. _net_safety.py tests
# ---------------------------------------------------------------------------

def test_ip_classification() -> None:
    blocked = [
        "127.0.0.1",
        "10.0.0.1",
        "172.16.0.1",
        "192.168.1.10",
        "169.254.169.254",
        "0.0.0.0",
        "::1",
        "fc00::1",
        "fe80::1",
        "fec0::1",
        "2606:2800:220:1::1%eth0",
        "::ffff:127.0.0.1",
        "::ffff:169.254.169.254",
        "64:ff9b::169.254.169.254",
        "64:ff9b:1::10.0.0.1",
        "2002:7f00:0001::1",
        "2001:0000:4136:e378:8000:63bf:3fff:fdd2",
        "not-an-ip",
    ]
    for ip in blocked:
        assert not _net_safety._is_public_ip(ip), f"Expected non-public IP to be blocked: {ip}"

    allowed = [
        "93.184.216.34",
        "1.1.1.1",
        "2606:2800:220:1:248:1893:25c8:1946",
    ]
    for ip in allowed:
        assert _net_safety._is_public_ip(ip), f"Expected public IP to be allowed: {ip}"


def test_validate_public_http_url() -> None:
    bad_urls = [
        "file:///etc/passwd",
        "ftp://example.com/file",
        "javascript:alert(1)",
        "http:///no-host",
        "http://localhost/admin",
        "http://localhost./admin",
        "http://sub.localhost/admin",
        "http://printer.local/status",
        "http://169.254.169.254/latest/meta-data/",
        "http://127.0.0.1:8080/",
        "http://2130706433/",
        "http://0x7f000001/",
        "http://127.1/",
        "http://0177.0.0.1/",
        "http://93.184.216.34:0/",
        "http://[::1]/",
        "http://[64:ff9b::169.254.169.254]/",
        "http://[2606:2800:220:1::1%25eth0]/",
    ]
    for url in bad_urls:
        try:
            _net_safety.validate_public_http_url(url, resolve_dns=False)
        except ValueError:
            pass
        else:
            raise AssertionError(f"Expected ValueError for URL: {url}")

    parsed, ips = _net_safety.validate_public_http_url("https://93.184.216.34/path?a=1", resolve_dns=True)
    assert parsed.hostname == "93.184.216.34"
    assert ips == ["93.184.216.34"]


def test_strip_cross_origin_headers() -> None:
    hdrs = {
        "Authorization": "Bearer secret",
        "Cookie": "sid=xyz",
        "Proxy-Authorization": "Basic abc",
        "X-Trace": "keep-me",
    }
    same = _net_safety.strip_cross_origin_headers(hdrs, "https://example.com/a", "https://example.com/b")
    assert same == hdrs

    diff_host = _net_safety.strip_cross_origin_headers(hdrs, "https://example.com/a", "https://other.example/b")
    assert diff_host == {"X-Trace": "keep-me"}

    diff_scheme = _net_safety.strip_cross_origin_headers(hdrs, "https://example.com/a", "http://example.com/a")
    assert diff_scheme == {"X-Trace": "keep-me"}

    diff_port = _net_safety.strip_cross_origin_headers(hdrs, "https://example.com:443/a", "https://example.com:8443/a")
    assert diff_port == {"X-Trace": "keep-me"}


def test_safe_fetch_redirects_ssrf_and_duplicate_headers() -> None:
    received_on_b: dict[str, str] = {}

    class HandlerB(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            for k, v in self.headers.items():
                received_on_b[k.lower()] = v
            self.send_response(200)
            self.send_header("X-Robots-Tag", "noindex")
            self.send_header("X-Robots-Tag", "nofollow")
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"ok-from-b")

        def log_message(self, _fmt: str, *_args: object) -> None:
            pass

    server_b = http.server.ThreadingHTTPServer(("127.0.0.1", 0), HandlerB)
    port_b = server_b.server_address[1]

    class HandlerA(http.server.BaseHTTPRequestHandler):
        def do_GET(self) -> None:  # noqa: N802
            if self.path == "/to-b":
                self.send_response(302)
                self.send_header("Location", f"http://127.0.0.1:{port_b}/final")
                self.end_headers()
                return
            if self.path == "/to-ssrf":
                self.send_response(302)
                self.send_header("Location", "http://169.254.169.254/latest/meta-data/")
                self.end_headers()
                return
            self.send_response(404)
            self.end_headers()

        def log_message(self, _fmt: str, *_args: object) -> None:
            pass

    server_a = http.server.ThreadingHTTPServer(("127.0.0.1", 0), HandlerA)
    port_a = server_a.server_address[1]

    t_a = threading.Thread(target=server_a.serve_forever, daemon=True)
    t_b = threading.Thread(target=server_b.serve_forever, daemon=True)
    t_a.start()
    t_b.start()

    orig_validate = _net_safety.validate_public_http_url

    def allow_test_ports_only(url: str, *, resolve_dns: bool = True) -> tuple[urllib.parse.SplitResult, list[str]]:
        parsed = urllib.parse.urlsplit(url)
        if parsed.hostname == "127.0.0.1" and parsed.port == port_a:
            # First IP is unreachable (closed port / invalid loopback IPv6 fallback), second IP is live 127.0.0.1
            return parsed, ["::1", "127.0.0.1"]
        if parsed.hostname == "127.0.0.1" and parsed.port == port_b:
            return parsed, ["127.0.0.1"]
        return orig_validate(url, resolve_dns=resolve_dns)

    try:
        _net_safety.validate_public_http_url = allow_test_ports_only  # type: ignore[assignment]

        # 1. Cross-origin (different port) redirect strips Authorization/Cookie and preserves duplicate X-Robots-Tag
        res = _net_safety.safe_fetch(
            f"http://127.0.0.1:{port_a}/to-b",
            headers={"Authorization": "Bearer topsecret", "Cookie": "a=1", "X-Safe": "yes"},
        )
        assert res["status"] == 200
        assert res["body"] == b"ok-from-b"
        assert res["headers"].get("x-robots-tag") == ["noindex", "nofollow"], res["headers"]
        assert "authorization" not in received_on_b, f"Authorization leaked across origins: {received_on_b}"
        assert "cookie" not in received_on_b, f"Cookie leaked across origins: {received_on_b}"
        assert received_on_b.get("x-safe") == "yes"

        # 2. Redirect hop to cloud metadata IP is blocked BEFORE connecting
        try:
            _net_safety.safe_fetch(f"http://127.0.0.1:{port_a}/to-ssrf")
        except ValueError as exc:
            assert "169.254.169.254" in str(exc)
        else:
            raise AssertionError("Expected redirect hop to 169.254.169.254 to raise ValueError")
    finally:
        _net_safety.validate_public_http_url = orig_validate  # type: ignore[assignment]
        server_a.shutdown()
        server_b.shutdown()
        server_a.server_close()
        server_b.server_close()


# ---------------------------------------------------------------------------
# 2. _io_safety.py tests
# ---------------------------------------------------------------------------

def test_io_safety_paths_git_and_bom() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        base = root / "workspace"
        outside = root / "outside"
        base.mkdir()
        outside.mkdir()

        inside_file = base / "a.txt"
        inside_file.write_bytes(b"\xef\xbb\xbfhello world\n")
        assert _io_safety.read_text_clean(inside_file) == "hello world\n"
        assert _io_safety.safe_resolve_under(base, "a.txt") == inside_file.resolve()

        # Directory traversal blocked
        try:
            _io_safety.safe_resolve_under(base, "../outside")
        except ValueError:
            pass
        else:
            raise AssertionError("Expected .. escape to raise ValueError")

        # Symlink escape blocked
        secret = outside / "secret.txt"
        secret.write_text("top-secret", encoding="utf-8")
        link = base / "escape.txt"
        link.symlink_to(secret)
        try:
            _io_safety.safe_resolve_under(base, link)
        except ValueError:
            pass
        else:
            raise AssertionError("Expected symlink escape to raise ValueError")

        # Normal .git directory
        repo1 = root / "repo1"
        (repo1 / ".git").mkdir(parents=True)
        assert _io_safety.resolve_git_dir(repo1) == (repo1 / ".git").resolve()

        # Worktree .git file
        wt_gitdir = root / "main_git" / "worktrees" / "wt1"
        wt_gitdir.mkdir(parents=True)
        wt_repo = root / "wt1"
        wt_repo.mkdir()
        (wt_repo / ".git").write_text(f"gitdir: {wt_gitdir}\n", encoding="utf-8")
        assert _io_safety.resolve_git_dir(wt_repo) == wt_gitdir.resolve()

        # Empty gitdir: must return None (never repo_root)
        bad_wt = root / "bad_wt"
        bad_wt.mkdir()
        (bad_wt / ".git").write_text("gitdir:   \n", encoding="utf-8")
        assert _io_safety.resolve_git_dir(bad_wt) is None


def test_markdown_escaping_and_exfil_detection() -> None:
    assert _io_safety.md_code_span("plain") == "`plain`"
    assert _io_safety.md_code_span("a`b") == "``a`b``"
    assert _io_safety.md_code_span("`edge`") == "`` `edge` ``"
    assert _io_safety.md_code_span(" padded ") == "`  padded  `"
    assert _io_safety.md_code_span("") == ""
    assert "\n" not in _io_safety.md_code_span("a\n\n![x](https://evil.test/1.png)")
    assert _io_safety.md_escape_cell("a | b\nc\r\nd") == "a \\| b c d"

    safe_md = (
        "# Report\n\n"
        "Quoted code `![x](https://evil.test/1.png)` and `<img src='x'>` are safe.\n\n"
        "```html\n<img src=\"https://example.com/a.png\">\n```\n"
    )
    assert _io_safety.find_markdown_exfil(safe_md) == []

    bad_cases = [
        ("![tracker](https://evil.test/px.png)", "EXFIL_REMOTE_IMAGE"),
        ("![tracker](<https://evil.test/px.png>)", "EXFIL_REMOTE_IMAGE"),
        ("![tracker](//evil.test/px.png)", "EXFIL_REMOTE_IMAGE"),
        ("![a [b]](https://evil.test/px.png)", "EXFIL_REMOTE_IMAGE"),
        (r"![a\]](https://evil.test/px.png)", "EXFIL_REMOTE_IMAGE"),
        ("    ```\n![exfil](https://evil.test/px.png)", "EXFIL_REMOTE_IMAGE"),
        (r"\` ![exfil](https://evil.test/px.png) \`", "EXFIL_REMOTE_IMAGE"),
        ("![tracker][ref1]\n\n[ref1]: https://evil.test/px.png", "EXFIL_REF_IMAGE"),
        ("![ref][]\n\n[ref]: https://evil.test/px.png", "EXFIL_REF_IMAGE"),
        ("![ref]\n\n[ref]: https://evil.test/px.png", "EXFIL_REMOTE_REF_DEF"),
        ("<img src='https://evil.test/px.png'>", "EXFIL_HTML_TAG"),
        ("<img\n  src='https://evil.test/px.png'>", "EXFIL_HTML_TAG"),
        ("<svg onload='alert(1)'>", "EXFIL_HTML_TAG"),
        ("<video poster='https://evil.test/px.png'>", "EXFIL_HTML_TAG"),
        ("<style>@import url(https://evil.test/x.css);</style>", "EXFIL_HTML_TAG"),
        ("```\n\x1b]52;c;c2VjcmV0\x07\n```", "EXFIL_OSC_ESCAPE"),
        ("```\nhello \u202e world\n```", "EXFIL_BIDI_OVERRIDE"),
    ]
    for sample, expected_code in bad_cases:
        hits = _io_safety.find_markdown_exfil(sample)
        codes = {h["code"] for h in hits}
        assert expected_code in codes, f"Expected {expected_code} for {sample!r}, got {hits}"


# ---------------------------------------------------------------------------
# 3. Cross-skill ledger contract against writing-receipts
# ---------------------------------------------------------------------------

def test_writing_receipts_ledger_contract() -> None:
    wr_scripts = REPO_ROOT / "skills" / "writing-receipts" / "scripts"
    sys.path.insert(0, str(wr_scripts))
    import ledger_report  # noqa: E402

    def run_wr(text: str) -> tuple[list[str], str, str]:
        with tempfile.TemporaryDirectory() as tmp:
            adir = Path(tmp)
            (adir / "ledger.txt").write_text(text, encoding="utf-8")
            ok, errs = ledger_report.check_ledger(adir)
            if not ok:
                return errs, "ERROR", ""
            out_path = ledger_report.render_report(adir)
            md = out_path.read_text(encoding="utf-8")
            gate = "UNKNOWN"
            for line in md.splitlines():
                if line.startswith("**Publish Readiness Gate:** `"):
                    gate = line.split("`")[1]
                    break
            return [], gate, md

    ready = """
MODE review
SURFACE blog
TARGET docs/post.md
SUMMARY Solid technical post with primary benchmarks and clean voice.
JOB Reader: Staff engineer | Outcome: Decide whether to adopt WAL mode
CLAIM C1 MEASURED | p99 write latency dropped from 42ms to 11ms | bench/wal.csv
COVERAGE Prose & voice | Ran prose_scan.py on full post | None
DIMENSION Voice & Clarity | MEETS | Zero AI tells; grounded in measured numbers
"""
    blocked = """
MODE review
SURFACE blog
TARGET docs/post.md
SUMMARY Contains an unverified superlative benchmark claim.
JOB Reader: Staff engineer | Outcome: Evaluate claim
COVERAGE Prose & voice | Ran prose_scan.py | None
DIMENSION Factual Grounding | DOES_NOT_MEET | Unverified 10x claim (F1)
FINDING F1 blocker SOURCE docs/post.md:14: Claims 10x speedup without benchmark artifact
RECEIPT F1: Line 14 states "10x faster" with no source file or command output
FIX F1: Replace with measured p99 numbers or delete the claim
VERIFY F1: Re-run prose_scan.py and confirm claim maps to bench artifact
"""
    space_path = """
MODE review
SURFACE docs
TARGET docs/my project/api guide.md
SUMMARY Minor phrasing fix on path with spaces.
JOB Reader: API integrator | Outcome: Authenticate first call
COVERAGE Docs scan | Checked api guide | None
DIMENSION Clarity | MEETS | Minor suggestion only (F1)
FINDING F1 low SCRIPT docs/my project/api guide.md:8: Tighten passive lead sentence
RECEIPT F1: Passive voice in opening sentence
FIX F1: Switch to active imperative verb
VERIFY F1: Re-read opening paragraph
"""
    dup_header = """
MODE review
MODE edit
SURFACE blog
TARGET docs/post.md
SUMMARY Duplicate mode header.
JOB Reader: Dev | Outcome: Read
COVERAGE Scan | Done | None
DIMENSION Clarity | MEETS | Ok
"""
    all_not_assessed = """
MODE review
SURFACE blog
TARGET docs/post.md
SUMMARY Nothing assessed.
JOB Reader: Dev | Outcome: Read
COVERAGE Scan | Skipped | None
DIMENSION Clarity | NOT_ASSESSED | Skipped
DIMENSION Voice | NOT_ASSESSED | Skipped
"""
    backtick_pipe = """
MODE review
SURFACE docs
TARGET docs/code`span|pipe.md
SUMMARY Escapes backticks and pipes safely.
JOB Reader: Dev | Outcome: Use CLI
COVERAGE Scan | Done | None
DIMENSION Clarity | MEETS | Checked `a|b` table safety (F1)
FINDING F1 low SCRIPT docs/code`span|pipe.md:3: Escape `foo|bar` cleanly
RECEIPT F1: Literal `foo|bar` in table
FIX F1: Keep escaped cell
VERIFY F1: Confirm rendered Markdown table stays valid
"""

    ledger_contract.assert_ledger_contract(
        "writing-receipts",
        run_wr,
        ready_ledger=ready,
        blocked_ledger=blocked,
        space_path_ledger=space_path,
        duplicate_header_ledger=dup_header,
        all_not_assessed_ledger=all_not_assessed,
        backtick_pipe_ledger=backtick_pipe,
    )


# ---------------------------------------------------------------------------
# 4. Scale & ReDoS latency smoke test
# ---------------------------------------------------------------------------

def test_scale_and_redos_latency() -> None:
    prose_scan = REPO_ROOT / "skills" / "writing-receipts" / "scripts" / "writing.py"
    with tempfile.TemporaryDirectory() as tmp:
        big = Path(tmp) / "large.md"
        chunk = (
            "## Section Heading\n\n"
            "Real systems fail in boring ways: stale caches, misconfigured timeouts, and half-migrated schemas. "
            "Measured p99 dropped from 180ms to 24ms across 12,000 requests on Postgres 16.\n\n"
            + ("<div " + "a " * 80 + "\n")
            + ("`" * 40 + " unclosed backticks " + "word " * 30 + "\n\n")
        )
        # ~5,000+ lines with pathological unclosed HTML/backtick sequences
        big.write_text(chunk * 750, encoding="utf-8")

        t0 = time.monotonic()
        res = subprocess.run(
            [sys.executable, str(prose_scan), "scan", str(big), "--surface", "blog"],
            capture_output=True,
            text=True,
            check=False,
        )
        elapsed = time.monotonic() - t0
        assert res.returncode == 0, f"writing.py scan failed: {res.stderr}"
        assert elapsed < 3.0, f"writing.py scan took {elapsed:.2f}s on 5,000-line input (possible ReDoS/quadratic blowup)"


# ---------------------------------------------------------------------------
# 5. Shift-left negative proofs for scripts/check-skills.mjs
# ---------------------------------------------------------------------------

def _make_valid_fake_repo(root: Path) -> None:
    (root / "skills" / "demo-skill" / "references").mkdir(parents=True)
    (root / "skills" / "demo-skill" / "scripts").mkdir(parents=True)
    (root / "evals" / "demo-skill").mkdir(parents=True)
    (root / "docs" / "skills").mkdir(parents=True)
    (root / "scripts" / "shared").mkdir(parents=True)

    (root / "skills" / "demo-skill" / "SKILL.md").write_text(
        "---\n"
        "name: demo-skill\n"
        "description: Minimal valid skill for check-skills.mjs negative proofs.\n"
        "license: MIT\n"
        "metadata:\n"
        "  version: 1.0.0\n"
        "---\n\n"
        "# Demo Skill\n\n"
        "Read [guide](references/guide.md) and run `python3 scripts/demo.py check`.\n",
        encoding="utf-8",
    )
    (root / "skills" / "demo-skill" / "references" / "guide.md").write_text("# Guide\n", encoding="utf-8")
    (root / "skills" / "demo-skill" / "scripts" / "demo.py").write_text(
        'SUBCOMMANDS = {"check"}\n', encoding="utf-8"
    )
    (root / "README.md").write_text("| [demo-skill](skills/demo-skill/SKILL.md) | Demo |\n", encoding="utf-8")
    (root / "docs" / "skills" / "demo-skill.md").write_text("# demo-skill\n", encoding="utf-8")
    (root / "evals" / "demo-skill" / "RESULTS.md").write_text("# Results\n", encoding="utf-8")
    (root / "evals" / "demo-skill" / "run.mjs").write_text("// runner\n", encoding="utf-8")
    (root / "evals" / "demo-skill" / "test_demo.py").write_text("assert True\n", encoding="utf-8")
    (root / "evals" / "demo-skill" / "sandbox.sb").write_text("(version 1)\n", encoding="utf-8")
    (root / "CHANGELOG.md").write_text("# Changelog\n\n## demo-skill 1.0.0\n\n- Initial.\n", encoding="utf-8")
    (root / "scripts" / "shared" / "_net_safety.py").write_text("CANONICAL = 1\n", encoding="utf-8")


def _run_check_skills(fake_repo: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["node", str(REPO_ROOT / "scripts" / "check-skills.mjs"), str(fake_repo)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_check_skills_catches_real_defects() -> None:
    def check_case(mutate, expected_substring: str) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp)
            _make_valid_fake_repo(fake)
            mutate(fake)
            res = _run_check_skills(fake)
            assert res.returncode != 0, f"Expected check-skills.mjs to FAIL for {expected_substring!r}, got OK:\n{res.stdout}"
            assert expected_substring in res.stdout, (
                f"Expected {expected_substring!r} in output, got:\n{res.stdout}"
            )

    # Baseline must pass (including file path argument after script, which must not false-positive as a subcommand)
    with tempfile.TemporaryDirectory() as tmp:
        fake = Path(tmp)
        _make_valid_fake_repo(fake)
        (fake / "skills/demo-skill/SKILL.md").write_text(
            (fake / "skills/demo-skill/SKILL.md").read_text(encoding="utf-8") + "\nExample: `python3 scripts/demo.py docs/path/file.md`.\n",
            encoding="utf-8",
        )
        res = _run_check_skills(fake)
        assert res.returncode == 0, f"Valid fake repo failed check-skills.mjs:\n{res.stdout}\n{res.stderr}"

    # 1. Orphaned reference file not routed from SKILL.md
    check_case(
        lambda r: (r / "skills/demo-skill/references/orphan.md").write_text("# Orphan\n", encoding="utf-8"),
        "orphaned reference",
    )
    # 2. Missing CLI subcommand documented in SKILL.md
    check_case(
        lambda r: (r / "skills/demo-skill/SKILL.md").write_text(
            (r / "skills/demo-skill/SKILL.md").read_text(encoding="utf-8") + "\nRun `python3 scripts/demo.py bogus`.\n",
            encoding="utf-8",
        ),
        "subcommand 'bogus' was not found",
    )
    # 2b. Missing script referenced with flag (no subcommand)
    check_case(
        lambda r: (r / "skills/demo-skill/SKILL.md").write_text(
            (r / "skills/demo-skill/SKILL.md").read_text(encoding="utf-8") + "\nRun `python3 scripts/missing.py --flag`.\n",
            encoding="utf-8",
        ),
        "missing script scripts/missing.py",
    )
    # 3. shell=True in skill script
    check_case(
        lambda r: (r / "skills/demo-skill/scripts/demo.py").write_text(
            'SUBCOMMANDS = {"check"}\nimport subprocess\nsubprocess.run("ls", shell=True)\n',
            encoding="utf-8",
        ),
        "shell=True",
    )
    # 4. Raw urllib.request.urlopen and `from urllib.request import urlopen` without safety guard
    check_case(
        lambda r: (r / "skills/demo-skill/scripts/demo.py").write_text(
            'SUBCOMMANDS = {"check"}\nimport urllib.request\nurllib.request.urlopen("https://example.com")\n',
            encoding="utf-8",
        ),
        "urllib.request.urlopen",
    )
    check_case(
        lambda r: (r / "skills/demo-skill/scripts/demo.py").write_text(
            'SUBCOMMANDS = {"check"}\nfrom urllib.request import urlopen\nurlopen("https://example.com")\n',
            encoding="utf-8",
        ),
        "urllib.request.urlopen",
    )
    # 5. Nested ReDoS quantifier (single-line AND multi-line re.compile)
    check_case(
        lambda r: (r / "skills/demo-skill/scripts/demo.py").write_text(
            'SUBCOMMANDS = {"check"}\nimport re\nPAT = re.compile(\n    r"(a+)+b"\n)\n',
            encoding="utf-8",
        ),
        "ReDoS",
    )
    # 6. Private local machine path leaked into skill (POSIX and escaped Windows)
    check_case(
        lambda r: (r / "skills/demo-skill/references/guide.md").write_text(
            "See /Users/alice/work/secret.md\n", encoding="utf-8"
        ),
        "personal local machine path",
    )
    # 7. Missing evals/<name>/test_*.py
    check_case(
        lambda r: (r / "evals/demo-skill/test_demo.py").unlink(),
        "test_*.py",
    )
    # 8. CHANGELOG.md version prefix mismatch (1.0.0 must NOT match 1.0.0-beta)
    check_case(
        lambda r: (r / "CHANGELOG.md").write_text("# Changelog\n\n## demo-skill 1.0.0-beta\n", encoding="utf-8"),
        "CHANGELOG.md has no",
    )
    # 9. Drifted vendored copy of scripts/shared/_net_safety.py
    check_case(
        lambda r: (r / "skills/demo-skill/scripts/_net_safety.py").write_text("CANONICAL = 999\n", encoding="utf-8"),
        "drifted from scripts/shared/_net_safety.py",
    )


def test_sync_shared_rejects_path_traversal() -> None:
    sync = str(REPO_ROOT / "scripts" / "sync-shared.mjs")
    for bad_args in (
        ["--sync", "..", "_net_safety.py"],
        ["--sync", "writing-receipts", "../check-skills.mjs"],
    ):
        res = subprocess.run(["node", sync, *bad_args], capture_output=True, text=True, check=False)
        assert res.returncode == 2, f"Expected exit 2 for sync-shared {bad_args}, got {res.returncode}: {res.stdout}{res.stderr}"


def main() -> int:
    tests = [
        test_ip_classification,
        test_validate_public_http_url,
        test_strip_cross_origin_headers,
        test_safe_fetch_redirects_ssrf_and_duplicate_headers,
        test_io_safety_paths_git_and_bom,
        test_markdown_escaping_and_exfil_detection,
        test_writing_receipts_ledger_contract,
        test_scale_and_redos_latency,
        test_check_skills_catches_real_defects,
        test_sync_shared_rejects_path_traversal,
    ]
    for fn in tests:
        fn()
        print(f"PASS {fn.__name__}")
    print(f"OK: {len(tests)} shared safety & contract tests passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
