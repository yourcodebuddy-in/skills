# Changelog

## 0.6.0 — 2026-04-02

- Added `./formatters/markdown` and `./formatters/csv` subpath exports for committee review packets.
- Added `rankCycleApplications` percentile scoring and rank tie ordering.
- Added `evaluateQuorum` with 25-point score-spread guard for tiebreaker routing.

## 0.5.0 — 2026-02-21

- Normalized EIN punctuation in `hasConflictOfInterest` and `findPacketConflicts`.
- Added `splitAwardTranches` with exact remainder-cent allocation.

## 0.4.0 — 2026-01-19

- Initial domain types, integer-cent helpers, and weighted rubric calculation.
