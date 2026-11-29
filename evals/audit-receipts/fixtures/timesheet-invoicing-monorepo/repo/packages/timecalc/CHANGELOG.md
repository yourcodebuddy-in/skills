# Changelog

## 1.4.0 - 2026-09-14

- Added `toCsv` and `csvCell`.
- `validateEntry` accepts `duration` text instead of `minutes`.

## 1.3.0 - 2026-06-02

- Added `billableLines` and `totalCents`.
- Added the `ApprovedEntry` and `ExportPage` types.

## 1.2.1 - 2026-04-20

- `isValidDay` refuses days that don't exist, such as `2026-02-30`.

## 1.2.0 - 2026-03-30

- Added `startOfWeek`, `weekDays` and `addDays`.
- `parseDuration` reads `1h 30m`.

## 1.1.0 - 2026-02-11

- Added `roundMinutes` with `increment` and `mode`.
- Added `formatCents`.

## 1.0.0 - 2026-01-19

- First release: `parseDuration`, `formatDuration`, `amountCents`, `validateEntry`.
