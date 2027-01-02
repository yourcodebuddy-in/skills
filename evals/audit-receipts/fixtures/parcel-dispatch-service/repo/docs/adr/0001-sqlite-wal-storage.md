# ADR 0001: Single-File SQLite Storage with WAL Mode

## Status

Accepted

## Context

Regional parcel hubs run on small on-premise Linux hosts with intermittent wide-area connectivity. Managing a separate PostgreSQL server and connection pooler at every depot hub adds operational overhead that small regional teams cannot staff.

## Decision

Store each regional hub's parcels, manifests, webhook receipts, and billing adjustments in a single SQLite database file:

- Enable `PRAGMA journal_mode = WAL` so concurrent readers (billing reports, exports) do not block manifest writes.
- Enable `PRAGMA foreign_keys = ON` on every connection.
- Set `PRAGMA busy_timeout = 5000` to absorb brief write contention across HTTP worker threads.
- Partition multi-depot records in shared tables using an explicit `depot_id` column on every tenant-owned row.

## Consequences

- Zero external database dependencies for hub installation and backup.
- Every API query that reads or mutates depot records must scope by the authenticated `depot_id`.
- Read-only operational commands such as `reconcile` can safely open the WAL database with `?mode=ro`.
