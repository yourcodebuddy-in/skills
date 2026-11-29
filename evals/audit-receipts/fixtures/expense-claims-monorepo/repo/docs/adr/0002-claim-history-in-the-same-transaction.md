# 2. Claim history is written in the same transaction

Date: 2025-12-02
Status: accepted

## Context

Finance teams are asked by their auditors who approved, rejected or changed a claim, and when. Logs are
rotated after 30 days, so they can't answer that.

## Decision

Every change to a claim's status or lines writes a row to `claim_events` (who, what, when, and a short
detail such as a rejection reason) in the same database transaction as the change itself. A change
without its event must not be possible, and neither must an event without its change.

The history is shown in `GET /claims/:id` and is never edited or deleted.

## Consequences

Store functions that change a claim take the acting user. Background work that changes claims, such as
the payout worker, records itself as the actor `system`.
