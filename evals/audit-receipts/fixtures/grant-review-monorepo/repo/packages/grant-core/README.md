# @grant-review/core

Core domain helpers shared by `@grant-review/reviewer-cli`, `@grant-review/intake-api`, and external foundation integrations.

## Exports

- `@grant-review/core` — types, integer-cent money helpers, tranche splitting, rubric validation, score summaries, conflict-of-interest checks, quorum evaluation, cycle ranking, and date helpers.
- `@grant-review/core/formatters/csv` — CSV packet export formatter.
- `@grant-review/core/formatters/markdown` — Markdown committee briefing formatter.

## Basic usage

```ts
import {
  splitAwardTranches,
  hasConflictOfInterest,
  evaluateQuorum,
  rankCycleApplications,
} from "@grant-review/core";

const tranches = splitAwardTranches(100_000_00, 3, [
  "2026-07-01",
  "2026-10-01",
  "2027-01-01",
]);
```

## Notes

- All monetary values are integer cents; percentages and rubric weights are integer basis points (`10000 === 100%`).
- Conflict checks normalize applicant tax IDs (EINs) by stripping non-digit characters before comparison.
- Quorum requires at least three non-conflicted reviewer scores with a score spread of 25 points or less on the 0–100 rubric scale.
