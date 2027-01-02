"""Reusable cross-skill ledger security & gate contract assertions.

Skills keep their own domain-specific ledger directives (CITE/REFUTE, BARPOINT,
SIGNAL_STOP, MEDIA_STOP, CLAIM/JOB), while this contract harness verifies the
shared security, parsing, and non-compensatory gate invariants every receipt
ledger must satisfy.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Callable

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "scripts" / "shared"))

from _io_safety import find_markdown_exfil  # noqa: E402

BLOCKING_GATES = frozenset({
    "BLOCKED",
    "BLOCK",
    "DO_NOT_SHIP",
    "DO NOT SHIP",
    "STOP",
    "HOLD",
    "FAIL",
    "NEEDS_REWORK",
})

READY_GATES = frozenset({
    "READY",
    "PASS",
    "SHIP",
    "PUBLISH_READY",
    "READY_WITH_WARNINGS",
    "APPROVE",
})


def assert_report_safe_against_exfil(rendered_md: str, *, context: str = "report") -> None:
    """Fail if rendered Markdown contains remote images, HTML exfil tags, OSC escapes, or BiDi controls."""
    hits = find_markdown_exfil(rendered_md)
    assert not hits, f"{context}: rendered Markdown contains exfil/spoofing artifacts: {hits}"


def assert_ledger_contract(
    skill_name: str,
    run_ledger: Callable[[str], tuple[list[str], str, str]],
    *,
    ready_ledger: str,
    blocked_ledger: str,
    space_path_ledger: str,
    duplicate_header_ledger: str,
    all_not_assessed_ledger: str,
    backtick_pipe_ledger: str,
) -> None:
    """Verify six universal ledger invariants for a skill's ledger parser/renderer.

    `run_ledger(ledger_text)` must return `(errors, gate_status, rendered_markdown)`.
    """
    # 1. Clean READY ledger parses cleanly, reaches a READY gate, and renders safely.
    errs, gate, md = run_ledger(ready_ledger)
    assert not errs, f"{skill_name}: ready_ledger had unexpected errors: {errs}"
    assert gate.upper() in READY_GATES, f"{skill_name}: ready_ledger returned gate {gate!r}, expected one of {sorted(READY_GATES)}"
    assert_report_safe_against_exfil(md, context=f"{skill_name} ready_ledger")

    # 2. Blocker ledger must never clear the gate.
    errs_b, gate_b, md_b = run_ledger(blocked_ledger)
    assert not errs_b, f"{skill_name}: blocked_ledger had parse errors instead of cleanly blocking: {errs_b}"
    assert gate_b.upper() in BLOCKING_GATES, f"{skill_name}: blocked_ledger returned gate {gate_b!r}, expected blocking gate"
    assert_report_safe_against_exfil(md_b, context=f"{skill_name} blocked_ledger")

    # 3. File paths containing spaces must parse without errors.
    errs_s, _gate_s, md_s = run_ledger(space_path_ledger)
    assert not errs_s, f"{skill_name}: space_path_ledger failed to parse path with spaces: {errs_s}"
    assert_report_safe_against_exfil(md_s, context=f"{skill_name} space_path_ledger")

    # 4. Duplicate singleton headers must be rejected.
    errs_d, _gate_d, _md_d = run_ledger(duplicate_header_ledger)
    assert errs_d, f"{skill_name}: duplicate_header_ledger was accepted; expected duplicate-header error"

    # 5. All-NOT_ASSESSED ledger must never pass as READY.
    errs_n, gate_n, _md_n = run_ledger(all_not_assessed_ledger)
    assert errs_n or gate_n.upper() in BLOCKING_GATES, (
        f"{skill_name}: all_not_assessed_ledger passed with gate {gate_n!r} and no errors"
    )

    # 6. Targets/notes containing backticks and pipes must escape cleanly without breaking Markdown tables.
    errs_bp, _gate_bp, md_bp = run_ledger(backtick_pipe_ledger)
    assert not errs_bp, f"{skill_name}: backtick_pipe_ledger failed: {errs_bp}"
    assert_report_safe_against_exfil(md_bp, context=f"{skill_name} backtick_pipe_ledger")
    assert "\\|" in md_bp, f"{skill_name}: backtick_pipe_ledger did not escape '|' in rendered Markdown table"
