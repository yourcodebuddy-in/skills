#!/usr/bin/env python3
"""Tests for the checker that ships inside the skill. Needs git and Python 3.8 or later.

    python3 evals/review-receipts/test_check_review.py
"""

import os
import subprocess
import sys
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
        self.assert_fails(GOOD_NOTES.replace(PASSES, "PASSES 2 agents 0"), "TOO FEW PASSES")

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


if __name__ == "__main__":
    unittest.main()
