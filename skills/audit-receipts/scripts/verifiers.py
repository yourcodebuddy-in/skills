"""The `spots` and `verify-plan` commands: which notes the verifiers spot-check, and which findings each verifier gets."""

import hashlib
import math
from collections import defaultdict
from pathlib import Path

from ledger import build, files_by_slice, owner, read_scope
from shared import finding_order, slice_order

# Share of each slice's files whose notes a verifier checks against the file.
SPOT_SHARE = 0.05
MIN_SPOTS = 2

# Findings below medium get one verifier between them; the rest get one per slice or flow.
BATCHED = {"low", "nit"}


def spot_sample(commit, rows):
    """The files whose notes a verifier must check, chosen from the commit so they can't be guessed."""
    chosen = set()
    for paths in files_by_slice(rows).values():
        count = min(len(paths), max(MIN_SPOTS, math.ceil(len(paths) * SPOT_SHARE)))
        ranked = sorted(paths, key=lambda p: hashlib.sha256(f"{commit}:{p}".encode()).hexdigest())
        chosen.update(ranked[:count])
    return chosen


def spots(args):
    """Prints each slice's files whose notes a verifier checks."""
    commit, rows = read_scope(Path(args.dir))
    chosen = spot_sample(commit, rows)
    by_slice = defaultdict(list)
    for row in rows:
        if row["path"] in chosen:
            by_slice[row["slice"]].append(row["path"])
    for name in sorted(by_slice, key=lambda s: int(s[1:]) if s[1:].isdigit() else 0):
        print(f"{name}: {' '.join(sorted(by_slice[name]))}")
    return 0


def verify_plan(args):
    """Prints which findings and spot checks each verifier gets: one verifier per slice or flow for findings at
    medium and above, and one batch for low and nit findings and the spot checks of slices with no verifier."""
    folder = Path(args.dir)
    ledger, problems, _ = build(folder)
    bad = [p for p in problems if p.startswith(("BAD LINE", "DUPLICATE ID"))]
    if bad:
        print("Fix these lines first, or their findings are left out of the plan:")
        for row in bad:
            print(f"  {row}")
    own, batch, done = findings_to_verify(ledger)
    spot_files = spots_to_check(ledger)
    batch_spots = []
    for name in sorted(set(own) | set(spot_files), key=slice_order):
        spots_text = f"; spot checks {' '.join(sorted(spot_files[name]))}" if spot_files[name] else ""
        if own[name]:
            print(f"{name}: one verifier for {len(own[name])} at medium or above: {' '.join(own[name])}{spots_text}")
        else:
            batch_spots += sorted(spot_files[name])
    if batch or batch_spots:
        spots_text = f"; spot checks {' '.join(batch_spots)}" if batch_spots else ""
        print(f"batch: one verifier for {len(batch)} low and nit findings: {' '.join(batch) or 'none'}{spots_text}")
    if not own and not batch and not batch_spots:
        print("nothing left to verify")
    if done:
        print(f"{done} findings already have a verdict and are left out; duplicates are verified through the finding they duplicate")
    return 0


def findings_to_verify(ledger):
    """Findings with no verdict yet, by the reviewer that raised them, and the batch; and how many already have one."""
    own, batch, done = defaultdict(list), [], 0
    for fid, find in sorted(ledger["finds"].items(), key=lambda item: finding_order(item[0])):
        if fid in ledger["dups"]:
            continue
        if fid in ledger["verdicts"]:
            done += 1
        elif find["sev"] in BATCHED:
            batch.append(fid)
        else:
            own[owner(find["where"]) or "lead"].append(fid)
    return own, batch, done


def spots_to_check(ledger):
    """Each slice's sampled files with no SPOT line yet."""
    spot_files = defaultdict(list)
    chosen = spot_sample(ledger["commit"], ledger["rows"])
    for row in ledger["rows"]:
        if row["path"] in chosen and row["path"] not in ledger["spots"]:
            spot_files[row["slice"]].append(row["path"])
    return spot_files
