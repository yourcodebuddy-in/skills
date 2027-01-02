# Roadmap

## M1 — Internal Pilot (Completed, Q1 2026)

- Core rubric scoring, integer-cent tranche allocation, and EIN-normalized conflict checks in `@grant-review/core`.
- SQLite intake schema with per-foundation API keys and append-only score revisions in `@grant-review/intake-api`.
- Offline review packet export and conflict screening commands in `@grant-review/reviewer-cli`.

## M2 — First External Foundation Rollout (Current, Q2 2026)

- Multi-foundation onboarding for two partner foundations running up to 25,000 applications and 40,000 score records per annual cycle.
- End-to-end packet export from `intake-api`, offline scoring in `reviewer-cli`, and committee decision batch import back into `intake-api`.
- Tranche disbursement scheduling and webhook notifications to external accounting ledgers.

## M3 — Board Governance & Renewals (Next, Q3 2026)

- **Read-only board observer role:** Add a `board_observer` API key role that can view committee agendas and rollups across a foundation without modifying scores or triggering disbursements.
- **Multi-year grant renewals:** Link renewal applications to prior-year awards so program officers can compare historical disbursement completion before recommending renewal tranches.

## M4 — International Foundations (Planned, Q4 2026)

- **Multi-currency grant cycles:** Support EUR, GBP, and CAD cycles alongside USD with per-cycle currency codes on awards and disbursement receipts.
- **Cross-cycle annual analytics:** Aggregate historical acceptance rates and reviewer load across multiple cycles per foundation.
