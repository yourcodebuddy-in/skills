# 3. Fines count only days the branch is open

Date: 2026-01-08. Status: accepted.

## Context

Patrons complained about being fined for Sundays and holidays, when they couldn't have returned the
item at the desk. The book drops are emptied only when a branch opens, so an item dropped on a closed
day is checked in on the next open day anyway.

## Decision

An overdue fine is the daily rate times the number of days the loan's branch was open after the due
date, up to and including the day of return, capped per material. Closed weekdays and one-off closures
both come from the branch's calendar. `overdueFine` in `@shelfwise/circulation` is the only place the
rule lives.

## Consequences

- A fine can be smaller than "days late times rate"; staff explain this when asked.
- A branch calendar must be kept current, since a missing closure means a fine for that day.
