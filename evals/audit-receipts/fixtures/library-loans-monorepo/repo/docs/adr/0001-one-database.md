# 1. One SQLite database for the desk and the worker

Date: 2025-08-14. Status: accepted.

## Context

The consortium runs Shelfwise on one server per region. The desk and the nightly jobs need the same
data, and we want nothing to operate beyond the two Node processes.

## Decision

Both processes open the same SQLite file, in WAL mode so the desk keeps serving while the worker runs.
The schema lives in `@shelfwise/circulation/schema`, and each process runs its idempotent `migrate()` at
start. The worker runs from cron once a night, at 22:30, after every branch has closed.

## Consequences

- One file to back up. Writes are serialized; at our scale that is fine.
- A schema change is a release of `@shelfwise/circulation` and of both apps together.
