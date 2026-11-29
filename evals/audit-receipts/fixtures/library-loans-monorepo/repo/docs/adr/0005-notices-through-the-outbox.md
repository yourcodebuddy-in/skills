# 5. Notices go through the outbox

Date: 2026-01-12. Status: accepted.

## Context

Sending a message from inside a desk request would make check-in wait on the gateway, and a notice could
be lost if the request failed after the message went out, or sent for a change that was rolled back.

## Decision

Whatever causes a notice writes it to the `outbox` table in the same transaction as the change. The
worker's `send-notices` job sends waiting notices and records the outcome of each. The desk has no
gateway client.

## Consequences

- Notices go out once a night, not at once. Patrons were told this when holds launched.
- The outbox is also the record of what we told each patron.
