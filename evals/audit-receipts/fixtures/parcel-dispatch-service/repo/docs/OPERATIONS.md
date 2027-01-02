# Operations Guide

## Configuration

Load settings from `config/default.json` and override deployment secrets via environment variables:

| Setting | Env override | Default | Notes |
| --- | --- | --- | --- |
| `db_path` | `PARCEL_DB_PATH` | `./data/dispatch.db` | SQLite database file |
| `spool_dir` | `PARCEL_SPOOL_DIR` | `./data/spool` | Carrier handoff spool directory |
| `audit_log_path` | `PARCEL_AUDIT_LOG` | `./data/audit.jsonl` | Operational JSONL audit log |
| `rate_limit_per_minute` | `PARCEL_RATE_LIMIT_PER_MINUTE` | `60` | Per-depot API limit (HTTP 429 when exceeded) |
| `max_body_bytes` | `PARCEL_MAX_BODY_BYTES` | `1048576` | Max request payload size |
| `host` / `port` | `PARCEL_HOST` / `PARCEL_PORT` | `127.0.0.1` / `8080` | Bind address |
| `webhook_secret` | `PARCEL_WEBHOOK_SECRET` | *(required)* | Shared HMAC-SHA256 webhook secret |
| `depot_tokens` | `PARCEL_DEPOT_TOKENS` | `{}` | JSON map of `depot_id -> bearer_token` |

## Database & Reconciliation

Each regional hub stores data in a single SQLite database with WAL mode, foreign keys enabled, and a 5-second busy timeout (see `docs/adr/0001-sqlite-wal-storage.md`).

Nightly reconciliation runs via cron on each hub:

```bash
python3 -m parcel_dispatch.cli --config /etc/parcel-dispatch/hub.json reconcile --depot depot-north
```

The `reconcile` command opens the SQLite database in strict read-only URI mode (`?mode=ro`) so reconciliation checks can never modify production rows even if invoked during peak dispatch windows.

## Carrier Handoff Spool

When a depot dispatches a manifest, the service writes a JSON booking file to `spool_dir` for the local carrier daemon to pick up. Ensure `spool_dir` is writable by the service user and monitored for disk usage.

## Rate Limiting & Traffic Protection

Because each hub runs a single-process Python HTTP server over SQLite, keep `rate_limit_per_minute` at `60` (or lower for small hubs) so one misbehaving depot scanner cannot starve other depots on the same regional box. Depots hitting the cap receive HTTP `429` and back off using `Retry-After`.

## Log Shipping

`audit.jsonl` is shipped hourly to the shared regional support bucket. Per `docs/adr/0002-no-pii-in-audit-logs.md`, audit logs contain only operational IDs and status transitions, never recipient names or street addresses.
