# ADR 0001: Integer Cents and Basis Points for Grant Math

- **Status:** Accepted
- **Date:** 2026-01-18

## Context

Grant budgets, indirect-cost caps, and multi-tranche disbursement schedules are reconciled against external foundation accounting ledgers. Floating-point dollar values introduce rounding drift across split tranches and partial caps.

## Decision

All monetary amounts across `@grant-review/core`, `@grant-review/reviewer-cli`, and `@grant-review/intake-api` are represented as integer cents (`amountCents`, `budgetCents`, `awardCents`). Percentage shares and rubric weights are stored as integer basis points (`0` to `10000`, where `10000` equals `100%`). Tranche splits distribute any remainder cents (`totalCents % trancheCount`) one cent at a time to the earliest tranches so the sum of tranches always equals `totalCents` exactly.

## Consequences

- Every persisted money column in SQLite is an `INTEGER`.
- Display layers format integer cents to currency strings at the edge without feeding formatted strings back into calculations.
