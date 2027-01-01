#!/usr/bin/env python3
"""Unit tests for skills/writing-receipts/scripts/writing.py (stdlib unittest only)."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT_DIR = ROOT / "skills" / "writing-receipts" / "scripts"
WRITING_PY = SCRIPT_DIR / "writing.py"
sys.path.insert(0, str(SCRIPT_DIR))

from ledger_report import check_doc_drift, check_ledger, render_report  # noqa: E402
from prose_scan import check_fidelity, scan_text  # noqa: E402


class TestProseScan(unittest.TestCase):
    def test_masks_code_blocks_blockquotes_double_backticks_and_heading_code(self):
        text = """# Why `SOC 2 certified` and `<TOKEN>` appear in examples

```python
# In today's rapidly evolving landscape, SOC 2 certified 10x faster
# I hope this helps!
msg = "delve underscore showcase pivotal crucial"
```

> "In today's rapidly evolving landscape, we are SOC 2 certified and delve into pivotal tapestry."

Use ``foo`` and SOC 2 certified and ``bar`` on the same line to ensure double-backticks do not invert masking.
"""
        res = scan_text(text, source="mask.md", surface="docs")
        # Heading code should be masked (no UNRESOLVED_MARKER from <TOKEN>, no SOC2 from heading)
        heading_issues = [i for i in res["issues"] if i["line"] == 1]
        self.assertEqual(heading_issues, [], f"Heading code leaked: {heading_issues}")
        # Prose between two ``double backtick`` spans MUST still be scanned and catch SOC 2 certified!
        soc_lines = [i["line"] for i in res["issues"] if i["code"] == "LEGAL_SOC2_CERTIFIED"]
        self.assertEqual(soc_lines, [11], f"Expected line 11 SOC2 caught between double backticks, got {soc_lines}")
        codes = {i["code"] for i in res["issues"]}
        self.assertNotIn("LLM_RESIDUE", codes)
        self.assertNotIn("THROAT_CLEARING_OPENER", codes)
        self.assertNotIn("LEXICAL_SLOP_CLUSTER", codes)

    def test_catches_legal_compliance_and_llm_residue_blockers(self):
        text = """# Pricing

We are SOC 2 Type II certified and HIPAA certified with 10x faster queries.
I hope this helps! Visit [click here](https://example.com?utm_source=chatgpt.com).
"""
        res = scan_text(text, source="bad.md", surface="copy")
        codes = {i["code"]: i["severity"] for i in res["issues"]}
        self.assertEqual(codes.get("LEGAL_SOC2_CERTIFIED"), "blocker")
        self.assertEqual(codes.get("LEGAL_HIPAA_CERTIFIED"), "blocker")
        self.assertEqual(codes.get("LLM_RESIDUE"), "blocker")
        self.assertEqual(codes.get("UNMETHODOLOGIZED_MULTIPLIER"), "high")
        self.assertEqual(codes.get("GENERIC_LINK_ANCHOR"), "medium")

    def test_cluster_gated_lexical_tells_ignore_single_word(self):
        single = "The database uses a comprehensive schema to track Postgres transactions cleanly.\n"
        res_single = scan_text(single, source="single.md", surface="blog")
        self.assertNotIn("LEXICAL_SLOP_CLUSTER", {i["code"] for i in res_single["issues"]})

        cluster = (
            "We delve into this intricate tapestry to underscore our pivotal, comprehensive, "
            "and seamless paradigm that elevates every workflow.\n"
        )
        res_cluster = scan_text(cluster, source="cluster.md", surface="blog")
        self.assertIn("LEXICAL_SLOP_CLUSTER", {i["code"] for i in res_cluster["issues"]})

    def test_structural_slop_lowercase_markers_and_invisible_unicode(self):
        text = (
            "In today's rapidly evolving cloud landscape, latency matters.\n"
            "This isn't about speed; it's about reliability, underscoring its pivotal role.\n"
            "Final thoughts: keep it clean. It's that simple.\n"
            "Hidden\u200bzero-width char and \U0001D401\U0001D428\U0001D425\U0001D41D fake bold.\n"
            "Need proof [source wanted: Q3 telemetry] before shipping.\n"
        )
        res = scan_text(text, source="slop.md", surface="copy")
        codes = {i["code"] for i in res["issues"]}
        self.assertIn("THROAT_CLEARING_OPENER", codes)
        self.assertIn("NEGATIVE_PARALLELISM", codes)
        self.assertIn("TRAILING_PARTICIPIAL_PUFF", codes)
        self.assertIn("META_NARRATION", codes)
        self.assertIn("SMUG_SIMPLICITY", codes)
        self.assertIn("INVISIBLE_UNICODE", codes)
        self.assertIn("UNICODE_FAKE_BOLD", codes)
        self.assertIn("UNRESOLVED_MARKER", codes)

    def test_register_protection_academic_grant_fiction(self):
        grant_text = "This transformative, comprehensive, pivotal proposal builds on preliminary pilot data.\n"
        res_grant = scan_text(grant_text, source="grant.md", surface="grant")
        self.assertNotIn("LEXICAL_SLOP_CLUSTER", {i["code"] for i in res_grant["issues"]})

        acad_text = "Our robust, comprehensive, crucial ablation shows a 3.2% gain on Table 2.\n"
        res_acad = scan_text(acad_text, source="paper.md", surface="academic")
        self.assertNotIn("LEXICAL_SLOP_CLUSTER", {i["code"] for i in res_acad["issues"]})

        fiction_text = "The city was 10x faster than his heartbeat, and studies show nothing about ghosts.\n"
        res_fic = scan_text(fiction_text, source="ch1.md", surface="fiction")
        codes = {i["code"] for i in res_fic["issues"]}
        self.assertNotIn("UNMETHODOLOGIZED_MULTIPLIER", codes)
        self.assertNotIn("WEASEL_ATTRIBUTION", codes)

    def test_flat_cadence_and_hero_h1_and_subhead_budgets(self):
        sent = "The distributed cache system stores compiled artifacts inside regional object storage buckets for fast builds."
        long_subhead = (
            "Connect your existing repositories, continuous integration runners, staging databases, "
            "and production monitoring clusters to automatically trace every latency regression across "
            "every microservice deployment without manual instrumentation or complex YAML maintenance overhead today."
        )
        text = (
            "# Build Fast Reliable Cloud Software Systems For Modern Enterprise Engineering Teams Scaling Globally Every Single Day\n\n"
            f"{long_subhead}\n\n"
            + " ".join([sent] * 5) + "\n"
        )
        res = scan_text(text, source="hero.md", surface="hero")
        codes = {i["code"] for i in res["issues"]}
        self.assertIn("HERO_H1_LONG", codes)
        self.assertIn("HERO_SUBHEAD_LONG", codes)
        self.assertIn("FLAT_CADENCE_RUN", codes)

    def test_markdown_tables_and_unclosed_hr_not_broken(self):
        rows = "\n".join(f"| Item {i} | Description of item {i} with ten extra words inside this cell |" for i in range(15))
        text = f"---\n\n# Table\n\n| Name | Desc |\n| --- | --- |\n{rows}\n"
        res = scan_text(text, source="table.md", surface="docs")
        self.assertGreater(res["metrics"]["words"], 50, "Unclosed leading --- should not swallow file as frontmatter")
        self.assertNotIn("LONG_PARAGRAPH", {i["code"] for i in res["issues"]})

    def test_github_anchors_zero_headings_anaphora_and_acronyms(self):
        text = (
            "# Voice & Anti-Slop Craft\n\n"
            "See [valid github slug](#voice--anti-slop-craft) and [broken](#missing-section) and `[ignored](#fake)`.\n\n"
            "We built a new cache layer for queries. We built a retry queue for workers. "
            "We built a metrics collector for traces.\n\n"
            "NEVER edit VOICE.md or SKILL.md without ZQTX and Defined Protocol (DPRT) checks.\n"
        )
        res = scan_text(text, source="doc.md", surface="docs")
        anc_msgs = [i["message"] for i in res["issues"] if i["code"] == "BROKEN_INTERNAL_ANCHOR"]
        self.assertEqual(len(anc_msgs), 1, f"Expected only #missing-section broken, got: {anc_msgs}")
        self.assertIn("#missing-section", anc_msgs[0])
        self.assertIn("ANAPHORA_STACK", {i["code"] for i in res["issues"]})
        ac_msgs = [i["message"] for i in res["issues"] if i["code"] == "UNDEFINED_ACRONYM"]
        self.assertTrue(any("ZQTX" in m for m in ac_msgs), f"Expected ZQTX flagged: {ac_msgs}")
        for ignored in ("DPRT", "NEVER", "VOICE", "SKILL"):
            self.assertFalse(any(ignored in m for m in ac_msgs), f"False positive acronym {ignored}: {ac_msgs}")

        # Zero-heading doc should still catch broken internal anchor
        no_h = scan_text("Jump to [ghost](#nowhere).\n", source="flat.md", surface="docs")
        self.assertIn("BROKEN_INTERNAL_ANCHOR", {i["code"] for i in no_h["issues"]})

    def test_spoken_script_checks_and_runtime_metric(self):
        script = (
            "As mentioned above, our revenue reached $1,984,312.40 this quarter while the team "
            "rebuilt every onboarding workflow across fourteen different regional distribution centers without pausing.\n\n"
            "Smash that subscribe button right now! Thanks for watching.\n"
        )
        res = scan_text(script, source="yt.md", surface="script")
        codes = {i["code"] for i in res["issues"]}
        self.assertIn("WRITTEN_FOR_EYE_PHRASE", codes)
        self.assertIn("SCRIPT_UNROUNDED_NUMBER", codes)
        self.assertIn("SCRIPT_LONG_SENTENCE", codes)
        self.assertIn("SCRIPT_STACKED_CTA", codes)
        self.assertIn("SCRIPT_GOODBYE_CLIFF", codes)
        self.assertIn("spoken_minutes_145wpm", res["metrics"])

        # Clean rounded spoken numbers (including sub-dollar $0.05) and quoted adjacent short sentences must NOT false-flag
        clean_script = (
            'He said "we spent $10,000 on ads and $0.05 per click." Next week revenue crossed 1,000,000 views.\n'
        )
        res_clean = scan_text(clean_script, source="clean.md", surface="script")
        clean_codes = {i["code"] for i in res_clean["issues"]}
        self.assertNotIn("SCRIPT_UNROUNDED_NUMBER", clean_codes)
        self.assertNotIn("SCRIPT_LONG_SENTENCE", clean_codes)
        self.assertEqual(res_clean["metrics"]["sentences"], 2)

    def test_b2c_and_ad_compliance_checks(self):
        ad = (
            "Do you have acne? Struggling with insomnia? Our cosmeceutical serum cures acne in 7 days!\n"
            "Our cream repairs collagen overnight.\n"
            "Powerful anti-inflammatory botanicals inside. You won't believe #3. Results not typical.\n"
        )
        res = scan_text(ad, source="meta.md", surface="ad")
        codes = {i["code"]: i["severity"] for i in res["issues"]}
        fda_hits = [i for i in res["issues"] if i["code"] == "REG_FDA_DRUG_CLAIM"]
        self.assertEqual(len(fda_hits), 3, f"Expected all 3 FDA lines flagged independently: {fda_hits}")
        self.assertEqual(codes.get("REG_FDA_DRUG_CLAIM"), "blocker")
        self.assertEqual(codes.get("REG_META_PERSONAL_ATTR"), "high")
        self.assertEqual(codes.get("REG_ATYPICAL_DISCLAIMER"), "medium")
        self.assertEqual(codes.get("CLICKBAIT_VAGUE_TEASER"), "medium")

        # Compliant first-person UGC narrative must NOT trigger Meta Personal Attributes
        ugc = "I was struggling with insomnia until I switched my evening wind-down routine.\n"
        res_ugc = scan_text(ugc, source="ugc.md", surface="ad")
        self.assertNotIn("REG_META_PERSONAL_ATTR", {i["code"] for i in res_ugc["issues"]})

    def test_exec_crisis_and_pr_checks(self):
        crisis = (
            "Earlier today some tenants saw a temporary service anomaly with limited impact. "
            "We apologize for any inconvenience and worked tirelessly around the clock. "
            "75% of 4 respondents saw delays.\n"
        )
        res_c = scan_text(crisis, source="outage.md", surface="crisis")
        c_codes = {i["code"] for i in res_c["issues"]}
        self.assertIn("CRISIS_DEFENSIVE_EUPHEMISM", c_codes)
        self.assertIn("CRISIS_MINIMIZING_ADJECTIVE", c_codes)
        self.assertIn("EXEC_SMALL_N_PERCENT", c_codes)

        exec_doc = (
            "Every day you wait costs your business money. Sign by Friday to lock in Q3 pricing.\n"
            "Deliverables including but not limited to connectors on an as-needed basis.\n"
        )
        res_e = scan_text(exec_doc, source="sow.md", surface="exec")
        e_codes = {i["code"] for i in res_e["issues"]}
        self.assertIn("EXEC_FUD_PRESSURE", e_codes)
        self.assertIn("EXEC_ELASTIC_SOW_PHRASE", e_codes)

        pr_doc = "Loved your recent piece! We are thrilled to announce our revolutionary platform.\n"
        res_p = scan_text(pr_doc, source="pitch.md", surface="pr")
        self.assertIn("PR_PITCH_CLICHE", {i["code"] for i in res_p["issues"]})

    def test_empirical_docs_and_agents_md_checks(self):
        doc = (
            "See [overview](../overview.md).\n\n"
            "```bash\n"
            "npm install acme-sdk@latest\n"
            "curl -X POST https://api.example.com/v1/holds -d '{\"amount\": 500}'\n"
            "```\n\n"
            "```typescript\n"
            "// ... initialize client ...\n"
            "if (err.detail.includes('limit')) { retry(); }\n"
            "```\n"
        )
        res_d = scan_text(doc, source="quickstart.md", surface="docs")
        d_sev = {i["code"]: i["severity"] for i in res_d["issues"]}
        self.assertIn("DOCS_RELATIVE_PARENT_LINK", d_sev)
        self.assertIn("DOCS_UNPINNED_LATEST", d_sev)
        self.assertEqual(d_sev.get("DOCS_CURL_NO_CONTENT_TYPE"), "high")
        self.assertEqual(d_sev.get("DOCS_ELLIPSIS_CODE"), "high")
        self.assertIn("DOCS_PARSE_ERROR_MESSAGE", d_sev)

        # Read-only curl after `docker compose up -d` and `curl -G -d` must NOT false-flag Content-Type
        safe_shell = (
            "```bash\n"
            "docker compose up -d\n"
            "curl http://localhost:8080/health\n"
            "curl -G -d 'q=foo' https://api.example.com/search\n"
            "curl --json '{\"ok\":true}' https://api.example.com/v1/items\n"
            "```\n"
        )
        res_safe = scan_text(safe_shell, source="safe.md", surface="docs")
        self.assertNotIn("DOCS_CURL_NO_CONTENT_TYPE", {i["code"] for i in res_safe["issues"]})

        agents_md = (
            "## Directory Structure\n\n"
            "- You must not use Jest.\n"
            "- Never run rm -rf on build dirs.\n"
            "- Never touch Jest; use vitest instead.\n"
        )
        res_a = scan_text(agents_md, source="AGENTS.md", surface="docs")
        a_codes = {i["code"] for i in res_a["issues"]}
        self.assertIn("AGENTS_INIT_BLOAT", a_codes)
        prohib = [i for i in res_a["issues"] if i["code"] == "AGENTS_PROHIBITIVE_NO_REPLACEMENT"]
        self.assertEqual(len(prohib), 2, f"Expected both bare prohibitions flagged, got: {prohib}")


class TestFidelityProver(unittest.TestCase):
    def test_clean_edit_preserves_invariants_and_ignores_code_arrays(self):
        orig = (
            'Most teams report 14ms latency and 40% savings (Smith & Jones, 2025; \\cite[p. 4]{knuth}).\n'
            'He said "hi" and paused before "ok".\n'
            'The engineer said “latency dropped after adding the partial index” at https://example.com/post.\n'
            '```python\nx = arr[0]\n```\n'
        )
        rev = (
            'Most teams see 14ms latency and 40% savings (Smith & Jones, 2025; \\cite[p. 4]{knuth}).\n'
            'He said "hi" and waited before "ok".\n'
            'As noted, “latency dropped after adding the partial index” (https://example.com/post).\n'
            '```python\nx = arr[idx]\n```\n'
        )
        res = check_fidelity(orig, rev)
        self.assertEqual(res["summary"]["blocker"], 0, f"Unexpected blocker (code arr[0]?): {res['issues']}")
        self.assertEqual(res["summary"]["high"], 0, f"Unexpected high (short-quote merge?): {res['issues']}")
        self.assertEqual(res["summary"]["medium"], 0)

    def test_detects_percent_mutation_100pct_injection_citations_and_smart_quotes(self):
        orig = (
            'Most teams save 40% on annual plans (Smith et al., 2025). '
            'The CTO stated “migration took three days” (https://example.com/case).\n'
        )
        rev = (
            'All teams always save 40 dollars with 100% reliability. '
            'The CTO stated “migration was instant”.\n'
        )
        res = check_fidelity(orig, rev)
        codes = {i["code"] for i in res["issues"]}
        self.assertIn("FIDELITY_DROPPED_NUMBERS", codes)  # 40% -> 40
        self.assertIn("FIDELITY_ADDED_NUMBERS", codes)
        self.assertIn("FIDELITY_DROPPED_CITATIONS", codes)
        self.assertIn("FIDELITY_DROPPED_URLS", codes)
        self.assertIn("FIDELITY_DROPPED_QUOTES", codes)
        self.assertIn("FIDELITY_HEDGE_DROPPED", codes)
        self.assertIn("FIDELITY_ABSOLUTE_INJECTED", codes)
        self.assertIn("100%", res["added_absolutes"])

        # Unary sign flip (-58% -> +58%) must be caught
        sign_res = check_fidelity("Latency changed -58% in Q4.\n", "Latency changed +58% in Q4.\n")
        self.assertIn("FIDELITY_DROPPED_NUMBERS", {i["code"] for i in sign_res["issues"]})
        self.assertIn("FIDELITY_ADDED_NUMBERS", {i["code"] for i in sign_res["issues"]})

        # Prepositional "about indexes" dropped during rewrite must NOT flag FIDELITY_HEDGE_DROPPED,
        # whereas quantitative "about 40%" dropped MUST flag it.
        prep_res = check_fidelity("It is not about indexes; it is about speed.\n", "Speed improved.\n")
        self.assertNotIn("FIDELITY_HEDGE_DROPPED", {i["code"] for i in prep_res["issues"]})
        quant_res = check_fidelity("Latency dropped about 40%.\n", "Latency dropped 40%.\n")
        self.assertIn("FIDELITY_HEDGE_DROPPED", {i["code"] for i in quant_res["issues"]})


class TestGitDrift(unittest.TestCase):
    def _git(self, cwd: Path, *args: str) -> None:
        subprocess.run(["git", *args], cwd=str(cwd), check=True, capture_output=True)

    def test_current_stale_untracked_out_of_repo_and_shallow_clone(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            repo = root / "origin_repo"
            repo.mkdir()
            self._git(repo, "init", "-q")
            self._git(repo, "config", "user.email", "test@example.com")
            self._git(repo, "config", "user.name", "Test")

            code = repo / "app.py"
            doc = repo / "README.md"
            code.write_text("print(1)\n", encoding="utf-8")
            doc.write_text("# App\n", encoding="utf-8")
            self._git(repo, "add", "-A")
            self._git(repo, "commit", "-q", "-m", "init")

            self.assertEqual(check_doc_drift(doc, [code])["status"], "CURRENT")

            code.write_text("print(2)\n", encoding="utf-8")
            self._git(repo, "add", "app.py")
            self._git(repo, "commit", "-q", "-m", "update code")
            self.assertEqual(check_doc_drift(doc, [code])["status"], "STALE")

            # Shallow depth=1 clone of a repo with 2 commits must return UNKNOWN, NEVER CURRENT!
            shallow = root / "shallow_repo"
            self._git(root, "clone", "-q", "--depth=1", f"file://{repo}", str(shallow))
            sh_res = check_doc_drift(shallow / "README.md", [shallow / "app.py"])
            self.assertTrue(sh_res["is_shallow"])
            self.assertEqual(sh_res["status"], "UNKNOWN", f"Depth=1 shallow clone falsely returned: {sh_res}")

            doc.write_text("# App v2\n", encoding="utf-8")
            self._git(repo, "add", "README.md")
            self._git(repo, "commit", "-q", "-m", "update doc")
            self.assertEqual(check_doc_drift(doc, [code])["status"], "CURRENT")

            # Directory code path must work cleanly (without failing git log --follow)
            pkg_dir = repo / "src"
            pkg_dir.mkdir()
            (pkg_dir / "mod.py").write_text("x = 1\n", encoding="utf-8")
            self._git(repo, "add", "src/mod.py")
            self._git(repo, "commit", "-q", "-m", "add src dir")
            self.assertEqual(check_doc_drift(doc, [pkg_dir])["status"], "STALE")

            untracked = repo / "new.py"
            untracked.write_text("x = 1\n", encoding="utf-8")
            self.assertEqual(check_doc_drift(doc, [untracked])["status"], "UNKNOWN")

            # Out-of-repo path and nonexistent doc must return UNKNOWN cleanly (no ValueError/FileNotFoundError)
            outside = root / "outside.py"
            outside.write_text("z = 1\n", encoding="utf-8")
            self.assertEqual(check_doc_drift(doc, [outside])["status"], "UNKNOWN")
            self.assertEqual(check_doc_drift(root / "no_such_dir" / "missing.md", [code])["status"], "UNKNOWN")


class TestLedgerAndReport(unittest.TestCase):
    def test_valid_blocked_ledger_passes_escapes_pipes_and_renders_job_map(self):
        with tempfile.TemporaryDirectory() as td:
            adir = Path(td)
            (adir / "ledger.txt").write_text(
                "\n".join([
                    "MODE review",
                    "SURFACE copy",
                    "TARGET pricing.md",
                    "SUMMARY BLOCKED by illegal compliance claim L-1.",
                    "JOB Champion: Staff engineer comparing usage pricing",
                    "CLAIM CL-1 MEASURED | 14ms median ingest | Telemetry Nov 2026 | p50",
                    "COVERAGE Forensic scan | writing.py scan --surface copy | Static text only",
                    "GAP Cold Reader | Not run in unit test",
                    "DIMENSION Job-Map & Reader Fit | MEETS | Clear buyer focus (tracks L-10 minor note)",
                    "DIMENSION Legal, Claims & Accessibility | DOES_NOT_MEET | Blocked by L-1",
                    "FINDING L-1 blocker SCRIPT pricing.md:10: Uses SOC 2 certified",
                    "RECEIPT L-1: writing.py scan reported LEGAL_SOC2_CERTIFIED at line 10",
                    "FIX L-1: Change to SOC 2 Type II audited",
                    "VERIFY L-1: python3 writing.py scan pricing.md --surface copy",
                ]) + "\n",
                encoding="utf-8",
            )
            ok, errs = check_ledger(adir)
            self.assertTrue(ok, f"Unexpected errors (token-boundary L-1 vs L-10?): {errs}")
            report_path = render_report(adir)
            content = report_path.read_text(encoding="utf-8")
            self.assertIn("**Publish Readiness Gate:** `BLOCKED`", content)
            self.assertIn("## Single-Page Job Map", content)
            self.assertIn(r"Telemetry Nov 2026 \| p50", content)

    def test_rejects_unproven_blocker_uncited_blocker_empty_fields_and_duplicates(self):
        with tempfile.TemporaryDirectory() as td:
            adir = Path(td)
            (adir / "ledger.txt").write_text(
                "\n".join([
                    "MODE review",
                    "SURFACE blog",
                    "TARGET post.md",
                    "SUMMARY Bad ledger.",
                    "COVERAGE Scan | ",
                    "DIMENSION Voice & Anti-Slop Craft | PARTLY_MEETS | Cites B-2",
                    "DIMENSION Legal, Claims & Accessibility | DOES_NOT_MEET | Only cites B-1",
                    "FINDING B-1 blocker INFERRED post.md:1: Vague hunch",
                    "FINDING B-2 blocker SCRIPT post.md:2: Chat residue",
                    "RECEIPT B-2: found residue",
                    "FIX B-2: delete",
                    "VERIFY B-2: rescan",
                ]) + "\n",
                encoding="utf-8",
            )
            ok, errs = check_ledger(adir)
            self.assertFalse(ok)
            joined = "\n".join(errs)
            self.assertIn("BAD COVERAGE", joined)
            self.assertIn("BLOCKER UNPROVEN", joined)
            self.assertIn("UNCITED BLOCKER", joined)
            self.assertIn("NON-FAILING DIMENSION CITES BLOCKER", joined)


class TestCLIIntegration(unittest.TestCase):
    def test_cli_scan_dir_fidelity_check_report_and_error_guards(self):
        with tempfile.TemporaryDirectory() as td:
            tpath = Path(td)
            p1 = tpath / "orig.md"
            p2 = tpath / "rev.md"
            out_json = tpath / "out.json"
            p1.write_text("# API\n\nLatency is 14ms.\n", encoding="utf-8")
            p2.write_text("# API\n\nMedian latency is 14ms.\n", encoding="utf-8")

            r_scan = subprocess.run(
                [sys.executable, str(WRITING_PY), "scan", str(tpath), "--surface", "docs", "--summary", "--out", str(out_json)],
                capture_output=True, text=True, check=True,
            )
            self.assertIn("Files scanned: 2", r_scan.stdout)
            self.assertTrue(out_json.is_file())
            self.assertEqual(json.loads(out_json.read_text(encoding="utf-8"))["summary"]["blocker"], 0)

            r_fid = subprocess.run(
                [sys.executable, str(WRITING_PY), "fidelity", str(p1), str(p2), "--summary"],
                capture_output=True, text=True, check=True,
            )
            self.assertIn("pass", r_fid.stdout.lower())

            # Passing a directory to fidelity or missing file to drift must exit 2 cleanly (not traceback)
            r_dir_err = subprocess.run(
                [sys.executable, str(WRITING_PY), "fidelity", str(tpath), str(p2)],
                capture_output=True, text=True,
            )
            self.assertEqual(r_dir_err.returncode, 2)
            r_drift_err = subprocess.run(
                [sys.executable, str(WRITING_PY), "drift", str(tpath / "missing.md"), str(p1)],
                capture_output=True, text=True,
            )
            self.assertEqual(r_drift_err.returncode, 2)


if __name__ == "__main__":
    unittest.main()
