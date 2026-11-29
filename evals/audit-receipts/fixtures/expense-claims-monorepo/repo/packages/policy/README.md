# @outlay/policy

Expense policy checks, money and currency helpers, and CSV reading and writing, as used by
[Outlay](https://github.com/outlay-app/outlay). Use it in your own HR or finance tools to check a claim
before sending it to the Outlay API, or to read Outlay's exports.

No runtime dependencies. Works in Node 20 and later and in browsers.

```sh
npm install @outlay/policy
```

## Checking a claim

```ts
import { evaluateClaim, resolvePolicy } from "@outlay/policy";

const policy = resolvePolicy({ currency: "EUR", timeZone: "Europe/Berlin" });
const result = evaluateClaim(lines, policy, { now: new Date() });

if (!result.ok) {
  for (const flag of result.flags) console.log(`line ${flag.line}: ${flag.message}`);
}
```

`evaluateClaim` never throws for bad line data. Each problem becomes a flag:

| Code | When |
| --- | --- |
| `invalid_date` | The date isn't a real YYYY-MM-DD date. |
| `future_date` | The date is after today in the policy's time zone. |
| `too_old` | The date is more than `maxAgeDays` days before today. |
| `no_rate` | The line is in another currency and `ratesFor` has no rate for its date. |
| `receipt_missing` | The converted amount is over `receiptRequiredOverMinor` and the line has no `receiptId`. |
| `over_daily_limit` | Lines in one category on one day add up to more than that category's daily limit. |

The result also tells you how many approvals the claim needs: `approvalsRequired` is 2 when the total is
at least `secondApprovalFromMinor`, otherwise 1.

## Policy settings

`resolvePolicy(overrides)` puts a company's settings on top of `defaultPolicy`:

| Setting | Default | Meaning |
| --- | --- | --- |
| `currency` | `"EUR"` | The company currency. Totals and limits are in it. |
| `timeZone` | `"UTC"` | The company's time zone, for "today". |
| `dailyLimitsMinor` | `{ meals: 6000, lodging: 25000 }` | Most per day per category (60.00 and 250.00). |
| `receiptRequiredOverMinor` | `2500` | Lines over 25.00 need a receipt. |
| `secondApprovalFromMinor` | `50000` | Claims of 500.00 or more need a second approval. |
| `maxAgeDays` | `90` | How old an expense may be. |

All amounts are integers in the currency's minor unit (cents for EUR).

## Money

```ts
parseMoney("1,234.50", "EUR"); // 123450
formatMoney(123450, "EUR"); // "€1,234.50"
formatMoney(99900, "SEK"); // "999.00 SEK"
convertMinor(10000, "USD", "EUR", { base: "EUR", rates: { USD: 1.08 } }); // { amountMinor: 9259, rate: 0.9259… }
```

Supported currencies: CHF, DKK, EUR, GBP, JPY, NOK, PLN, SEK and USD.

## CSV

`parseCsv(text)` reads CSV with a header row into records keyed by the lower-cased header names.
`toCsv(header, rows)` writes it back. Quoted fields and doubled quotes are handled; fields can't
contain line breaks.

## Dates

`isIsoDate`, `todayIso`, `daysBetween` and `monthBounds("2026-02")` (`{ from: "2026-02-01", to:
"2026-02-28" }`) work on plain YYYY-MM-DD strings.

## Versioning

Semantic versioning. Anything not described here is internal and may change in any release.
