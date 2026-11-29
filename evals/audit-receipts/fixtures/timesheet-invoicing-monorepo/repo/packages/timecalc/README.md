# @quarterhour/timecalc

Durations, rounding and billable amounts for time tracking. It's the library behind [Quarterhour](https://github.com/quarterhour/quarterhour)'s timesheets and invoices, published so that other tools can bill time the same way.

No dependencies. Works in Node 22.18 and later, Deno, Bun and browsers.

```sh
npm install @quarterhour/timecalc
```

## Durations

```ts
import { formatDuration, parseDuration } from "@quarterhour/timecalc";

parseDuration("1:30"); // 90
parseDuration("1.5"); // 90
parseDuration("1h 30m"); // 90
parseDuration("soon"); // null
formatDuration(90); // "1:30"
```

`parseDuration` returns whole minutes, or `null` when the text isn't a duration. A plain number is hours: `"2"` is 120 minutes.

Decimal hours to two places always land on the right minute. `"0.25"`, `"1.1"` and `"7.33"` become 15, 66 and 440 minutes, rounded to the nearest minute, with no floating-point drift: `"1.1"` is 66 minutes, never 65 or 67.

## Rounding

```ts
import { roundMinutes } from "@quarterhour/timecalc";

roundMinutes(52); // 45
roundMinutes(52, { mode: "up" }); // 60
roundMinutes(13, { increment: 6 }); // 12
```

| Option      | Default     | Meaning                                    |
| ----------- | ----------- | ------------------------------------------ |
| `increment` | `15`        | Size of one billing step, in minutes       |
| `mode`      | `"nearest"` | `"nearest"`, `"up"` or `"down"`            |

An increment of `1` leaves minutes unchanged. An increment that isn't a whole number throws a `RangeError`.

## Amounts and invoice lines

```ts
import { amountCents, billableLines, formatCents, totalCents } from "@quarterhour/timecalc";

amountCents(90, 12_000); // 18000: 90 minutes at $120.00 an hour
formatCents(18_000); // "$180.00"

const lines = billableLines(entries, { increment: 15 });
totalCents(lines);
```

Money is always an integer number of cents. `amountCents` rounds to the nearest cent.

`billableLines` makes one invoice line per day and project. It adds up that day's minutes for the project first and rounds the sum once, so ten 5-minute entries on one day bill as 50 minutes (45 or 60 after rounding), not as ten rounded entries. Entries with `billable: false` are left out. See [ADR 0002](../../docs/adr/0002-round-per-day-and-project.md) for why.

## Weeks

```ts
import { startOfWeek, weekDays } from "@quarterhour/timecalc";

startOfWeek("2026-03-11"); // "2026-03-09"
weekDays("2026-03-09"); // ["2026-03-09", …, "2026-03-15"]
```

Weeks run Monday to Sunday, as in ISO 8601. Days are `YYYY-MM-DD` strings and are never shifted by the time zone of the machine running the code.

## Validation

```ts
import { validateEntry } from "@quarterhour/timecalc";

const result = validateEntry({ date: "2026-03-09", duration: "1:15", projectId: 3 });
if (!result.ok) console.log(result.issues); // [{ field, message }, …]
```

An entry is at most 24 hours (`MAX_ENTRY_MINUTES`), and its description at most 500 characters. `billable` defaults to `true`.

## CSV

`toCsv(header, rows)` builds a CSV document with CRLF line ends. Text that starts with `=`, `+`, `-`, `@` or a tab gets a leading `'`, so spreadsheets show it instead of running it.

## Types

`ApprovedEntry` and `ExportPage` describe the Quarterhour export API, for tools that read it.

## Versioning

Semantic versioning. Changes are listed in [CHANGELOG.md](CHANGELOG.md).
