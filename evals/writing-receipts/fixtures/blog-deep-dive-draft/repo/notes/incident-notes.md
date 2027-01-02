# Incident & Benchmark Notes (2026-11-12)

- **Window:** 14:08–14:41 UTC (33 minutes) on 2026-11-12.
- **Symptom:** Checkout webhook workers hit `18.4%` HTTP 503 rate (`1,142` of `6,207` requests); p99 latency climbed from `34ms` to `4,820ms`.
- **Root cause:** A slow `UPDATE billing_invoices` query lacked a per-statement timeout (`statement_timeout` was `120s`), holding open PgBouncer transaction-mode slots (`default_pool_size = 40`). Meanwhile `src/retry.ts` retried `503`s with fixed `200ms` delay and zero jitter (`MAX_RETRIES = 6`), multiplying concurrent waiting clients by `6x` in under 15 seconds.
- **False turn (dead end):** At 14:16 UTC we bumped PgBouncer `default_pool_size` from `40` to `80`. p99 dipped briefly to `910ms` for 9 minutes, then Postgres hit `max_connections = 100` and started rejecting admin connections too.
- **Actual fix:**
  1. Set `statement_timeout = 3000` (3s) on the checkout pool in `src/pool.ts`.
  2. Added decorrelated jitter + `MAX_RETRIES = 3` + retry budget (`15%` cap of active requests) in `src/retry.ts`.
- **Post-fix measurement (2026-11-13 load test, n=50,000 synthetic checkout webhooks):** p99 held at `34ms` under injected 4s lock contention; `0` pool-exhaustion 503s.
- **Real trade-off / limitation:** A `3s` `statement_timeout` kills legitimate slow reporting queries if they accidentally share the checkout pool, and a `15%` retry budget sheds load earlier during a genuine primary failover (returning `503` with `Retry-After: 5` instead of queuing silently).
- **Do NOT invent:** No customer names, no revenue loss numbers, no SOC 2 claims.
