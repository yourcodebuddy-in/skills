# Changelog

## 1.4.0 (2026-10-06)

- `Policy.secondApprovalFromMinor` and `ClaimEvaluation.approvalsRequired`: claims above a limit need
  a second approval.
- `monthBounds(month)`.
- `ClaimSummary` gains `approvals` and `approvalsRequired`.

## 1.3.0 (2026-08-11)

- Other currencies: `convertMinor`, `RateTable`, `SUPPORTED_CURRENCIES`, and the `ratesFor` option of
  `evaluateClaim`. Lines without a rate get the `no_rate` flag.
- `formatMoney` writes currencies without a symbol as "1,234.50 SEK".

## 1.2.0 (2026-05-26)

- Rewritten in TypeScript; the package now ships its own type declarations.
- `parseCsv` skips blank lines and a byte order mark.

## 1.1.0 (2026-03-02)

- `over_daily_limit` adds up all lines in a category on the same day, not each line alone.
- `toCsv(header, rows)`.

## 1.0.0 (2026-01-19)

- First release: `evaluateClaim`, `resolvePolicy`, `defaultPolicy`, `parseMoney`, `formatMoney`,
  `parseCsv`.
