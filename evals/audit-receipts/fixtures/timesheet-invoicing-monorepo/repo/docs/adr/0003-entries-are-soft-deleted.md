# 0003. Entries are soft-deleted

- Status: accepted
- Date: 2026-06-16

## Context

Clients sometimes question an invoice months later. Agencies then need to show what was logged, including time that someone logged and later removed, and support needs to be able to restore an entry deleted by mistake. A deleted row can't do either.

## Decision

Deleting an entry sets its `deleted_at` and keeps the row. Nothing removes rows from `entries`. Every query that lists or totals entries filters on `deleted_at IS NULL`.

## Consequences

- The table only grows. At our volumes that is fine for years.
- Restoring an entry is clearing `deleted_at`.
- Reports on removed time are a query away.
