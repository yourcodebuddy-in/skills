# ADR 0002: SQLite Audit Trail, Append-Only Score Revisions, and UTC Calendar Days

- **Status:** Accepted
- **Date:** 2026-02-04

## Context

Partner foundations require an immutable audit trail of panelist scoring changes between initial independent review and post-panel calibration. In addition, program officers and intake servers operate across multiple North American and European time zones while managing shared grant deadlines and daily submission reports.

## Decision

1. **Append-only score revisions:** Updating a reviewer's score on an application inserts a new row into `review_scores` with `revision = previous_revision + 1` rather than updating the existing row in place. Uniqueness is enforced on `(application_id, reviewer_id, revision)` rather than `(application_id, reviewer_id)`. Read queries aggregate only the highest revision per `(application_id, reviewer_id)` so historical revisions remain auditable without double-counting in averages.
2. **UTC calendar days everywhere:** All persisted timestamps use UTC ISO-8601 (`Z`), and every cycle deadline evaluation, date formatter, and daily submission rollup across all packages must compute calendar dates in UTC rather than the host process's local time zone.
3. **WAL mode:** `intake-api` opens SQLite in WAL mode with foreign keys enabled.

## Consequences

- `review_scores` grows proportionally to score edits rather than staying 1:1 with `(application_id, reviewer_id)`; this is expected and required for foundation board audits.
- Host `TZ` differences must never alter cycle date strings, deadline labels, or daily rollup buckets.
