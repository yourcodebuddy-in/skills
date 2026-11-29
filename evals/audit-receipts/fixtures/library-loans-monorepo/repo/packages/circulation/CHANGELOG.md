# Changelog

## 1.4.0

- `parseCents` reads amounts with a leading `$`.
- Exported fixture builders from `@shelfwise/circulation/testing`.

## 1.3.0

- Added `lost-billed` notices and `LostBilledPayload`.
- `lostItemCharge` adds `LOST_PROCESSING_CENTS` to the replacement cost.

## 1.2.0

- Fines count only days the branch is open.
- Added `BranchCalendar`, `isOpen`, `nextOpenDay` and `openDaysBetween`.

## 1.1.0

- Added the `./schema` entry point.

## 1.0.0

- First release: loan rules, fines, eligibility and hold queues.
