# @grant-review/intake-api

HTTP service for multi-foundation grant application intake, peer review scoring, committee agendas, decision batch imports, and tranche disbursements.

## Running locally

```bash
PORT=4040 GRANT_DB_PATH=./intake.db node src/server.ts
```

## Endpoints

- `GET /api/applications` — paginated list of applications for the authenticated foundation (`sortBy`, `sortDir`, `limit`, `offset`).
- `POST /api/applications` — create an application in an open cycle.
- `GET /api/applications/:id` — fetch application details and latest score summary.
- `POST /api/applications/:id/scores` — append a new score revision after checking declared organization and EIN conflicts.
- `GET /api/cycles` — list cycles for the authenticated foundation.
- `GET /api/cycles/:cycleId/rollup` — daily submission counts for a cycle.
- `GET /api/cycles/:cycleId/committee-agenda` — list applications ready for committee voting.
- `POST /api/cycles/:cycleId/decisions/import` — import a committee decision batch.
- `POST /api/awards` — create an award and tranche schedule.
- `POST /api/awards/:awardId/disburse` — disburse a tranche using an `Idempotency-Key` header.
