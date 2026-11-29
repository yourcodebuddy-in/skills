# Changelog

## 2.3.1 (2026-11-20)

- `median` orders values numerically.

## 2.3.0 (2026-09-14)

- `buildGradebook` for whole-school gradebooks, matching students by `studentNumber`.
- `parseRoster` accepts headers in any case and with spaces, such as `Student Number`.

## 2.2.0 (2026-05-02)

- `@markbook/scoring/report` with `formatGradeLine` and `describeScore`, for grade emails.
- `FeedItem` type.

## 2.1.0 (2026-03-20)

- `parseRoster`, `parseCsv` and `RosterError`.
- `classStats` returns `high` and `low`.

## 2.0.0 (2026-02-02)

- `weightedAverage` leaves out categories with no graded work and scales up the others (see the portal's ADR 0002). In 1.x an empty category counted as 0%.
- `latePenaltyPercent` takes a `LatePolicy` object instead of three numbers.

## 1.1.0 (2025-11-18)

- `displayPercent`.

## 1.0.0 (2025-10-06)

- First release: `percentOf`, `letterGrade`, `daysLate`, `latePenaltyPercent`, `applyLatePenalty`, `weightedAverage`, `mean`, `median`.
