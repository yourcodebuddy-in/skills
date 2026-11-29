# @shelfwise/circulation

The circulation rules of the Shelfwise library consortium: loan periods, due dates, fines, borrowing
eligibility and hold queues, plus the database schema the consortium's tools share. It has no
dependencies and runs on Node 22 or later.

```sh
npm install @shelfwise/circulation
```

## Dates

Every date in this package is a library-local calendar date written `YYYY-MM-DD`, and every instant is
an ISO 8601 string in UTC. Turn "now" into a calendar date with the library's time zone:

```ts
import { localDate } from "@shelfwise/circulation";

const today = localDate(new Date(), "America/Chicago");
```

## Loans and fines

```ts
import { dueDate, overdueFine } from "@shelfwise/circulation";

const calendar = { closedWeekdays: [0], closures: ["2026-07-04"] };
dueDate("2026-03-02", "book", calendar); // "2026-03-23"
overdueFine("2026-03-23", "2026-03-26", "book", calendar); // 75
```

| Material | Loan | Fine per open day | Most a fine can reach |
| --- | --- | --- | --- |
| book | 21 days | $0.25 | $5.00 |
| dvd | 7 days | $1.00 | $10.00 |
| magazine | 7 days | $0.10 | $2.00 |
| kit | 14 days | $0.50 | $10.00 |

A due date that lands on a day the branch is closed moves to the next open day. Money is always an
integer number of cents; `parseCents("4.10")` reads an amount typed by staff and `formatCents(410)`
writes one.

## Who may borrow

`checkEligibility({ member, owedCents, openLoans, today })` returns `{ allowed, reasons }`, where each
reason is one of `card-expired`, `fines-owed` (owing $10.00 or more) and `loan-limit` (30 items for
adults, 15 for children).

## Holds

`queuePositions(holds)` gives each waiting hold its place in line, `nextInQueue(holds, titleId)` the hold
to fill next, and `readyHold(hold, readyOn)` marks a hold ready and sets its pickup date.

## Schema

`@shelfwise/circulation/schema` exports `migrate(db)`, which creates the shared tables on any object with
an `exec(sql)` method, such as a `node:sqlite` `DatabaseSync`.

## Types

`Member`, `Loan`, `Hold`, `BranchCalendar` and the notice payloads are exported as types from the main
entry point.
