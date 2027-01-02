// src/pool.ts — Before & After statement_timeout configuration
export const poolConfigBefore = {
  host: "pgbouncer.internal",
  port: 6432,
  max: 40,
  statementTimeoutMs: 120_000, // held transaction slots for up to 2 minutes
};

export const poolConfigAfter = {
  host: "pgbouncer.internal",
  port: 6432,
  max: 40,
  statementTimeoutMs: 3_000, // fail fast and return slot to PgBouncer
};
