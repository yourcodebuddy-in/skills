# 1. Money as integer minor units

Date: 2025-11-04
Status: accepted

## Context

Claims mix currencies, and the totals we pay out have to match the bank's to the cent. Floating-point
amounts drift (`0.1 + 0.2`), and a decimal type would need a dependency in the library.

## Decision

- Every amount is an integer in the currency's minor unit: cents for EUR, öre for SEK, yen for JPY.
- Text becomes an amount only through `parseMoney` in `@outlay/policy`, and an amount becomes text only
  through `formatMoney`.
- A line in another currency is converted to the company currency once, when the claim is submitted, at
  the rate for the day the expense was incurred. The converted amount and the rate are stored on the
  line, so later rate changes never move an approved total.

## Consequences

Rates themselves are floating point. A conversion rounds once, to the nearest minor unit, and that
rounded figure is what is stored, approved and paid.
