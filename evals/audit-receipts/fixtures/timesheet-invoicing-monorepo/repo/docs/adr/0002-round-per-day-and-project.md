# 0002. Round billed time once per day and project

- Status: accepted
- Date: 2026-05-28

## Context

Agencies bill in steps, usually 15 minutes. People log many short entries: a 5-minute call, a 10-minute fix, another call. Rounding each entry up to a step bills those three as 45 minutes for 20 minutes of work. Clients notice, and two of our pilot agencies had invoices disputed for it.

Rounding the whole month's total once is fair to the client but makes the invoice hard to check, because no line matches anything on a timesheet.

## Decision

Billed time is rounded once per day and project. `billableLines` in `@quarterhour/timecalc` adds up all billable minutes for one project on one day, rounds that sum once, and makes one invoice line of it. Individual entries are never rounded, and neither is the monthly total.

## Consequences

- An invoice line can't be traced to a single entry, only to a day on a timesheet.
- The amount for a day depends on every entry that day, so entries added after approval would change it; entries lock when a week is submitted.
- Other tools that use `@quarterhour/timecalc` get the same rule from `billableLines`.
