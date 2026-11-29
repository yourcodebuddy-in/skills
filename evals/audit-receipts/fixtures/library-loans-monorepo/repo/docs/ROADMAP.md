# Roadmap

## Done

- **M1, September 2025:** desk app with check-out, check-in and patron search, for Riverside Libraries.
- **M2, January 2026:** holds and the hold queue; the outbox and the nightly worker; email notices.
- **M3, June 2026:** lost-item billing, the fines report, text-message notices, and Oak Park Library
  joining as the second library. `@shelfwise/circulation` 1.4.0 published.

## Next: M4, first quarter of 2027

- **Automatic renewals.** The night before a loan is due, the worker renews it once if nobody is
  waiting for the title, and tells the patron. Needs a renewal count on loans and a renewal limit in the
  loan rules, and a new `renewed` notice.
- **Branch transfers.** An item checked in at one branch for a hold at another goes into transit, and the
  hold is ready only when the item arrives. Changes check-in, adds an `in-transit` item status and a
  "received" step at the desk.
- **Card payments.** Patrons pay fines by card at the desk terminal, through the consortium's payment
  provider. Payments are recorded through the same path as cash.

## Later

- Patron accounts on the public catalogue, so patrons can see their own loans and holds.
- Three more libraries asking to join in 2027.
