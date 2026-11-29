# 2. Money is integer cents

Date: 2025-08-20. Status: accepted.

## Context

Fines, payments and replacement costs are small amounts added up many times. Binary floating point
can't hold most decimal amounts exactly: `0.29 * 100` is `28.999999999999996`.

## Decision

Every amount is an integer number of cents, in the database, in code and in notice payloads. An amount
typed by staff is turned into cents with `parseCents` from `@shelfwise/circulation`, which reads the
digits as text and never multiplies a float. Amounts are turned back into text only for display, with
`formatCents`.

## Consequences

- No rounding anywhere, so totals always match the sum of their parts.
- Every form field that takes money goes through `parseCents`, which also gives staff a clear message
  for an amount it can't read.
