# grant-review-monorepo

Multi-foundation grant application intake, peer-review scoring, conflict screening, and committee award disbursement workspace.

## Scale and operating profile

Each external foundation runs one to four grant cycles per year. The first external rollout targets up to **25,000 applications** and **40,000 score records** per annual cycle across regional program teams, with single-instance SQLite WAL storage for the intake service.

## Workspaces

| Package | Path | Role |
| --- | --- | --- |
| `@grant-review/core` | `packages/grant-core` | Shared domain logic: money math, tranche splits, rubric scoring, conflict screening, quorum checks, cycle ranking, and packet formatters |
| `@grant-review/reviewer-cli` | `apps/reviewer-cli` | Command-line tool for program officers and panelists to screen packets, import score sheets, export review packets, and assemble committee decision batches |
| `@grant-review/intake-api` | `services/intake-api` | HTTP intake and disbursement service backed by `node:sqlite`, enforcing per-foundation API key scoping and conflict checks |

## Quickstart

Node 22.18+ runs the TypeScript sources directly with native type stripping.

```bash
node scripts/link-workspaces.mjs
node --test
```

## CLI reference (`@grant-review/reviewer-cli`)

- `reviewer-cli check-conflicts <packet.json> [--strict] [--json]`
  Screens all reviewer assignments in a packet against declared organization IDs and normalized tax IDs (EINs). When `--strict` is passed, `check-conflicts` exits with code `2` whenever one or more conflicts are found so foundation release pipelines can halt before distributing packets.
- `reviewer-cli import-scores <scores.csv>`
  Validates a reviewer score sheet CSV and prints normalized JSON score records.
- `reviewer-cli export-packet <packet.json> --format <csv|markdown>`
  Formats an application review packet using `@grant-review/core` formatters.
- `reviewer-cli build-decisions <scored-packet.json> --budget-cents <amount>`
  Produces a committee decision batch JSON payload ready for upload to `@grant-review/intake-api`.

## Intake API highlights (`@grant-review/intake-api`)

All `/api/*` routes require `Authorization: Bearer <api-key>`. Every API key belongs to a single foundation.

- `GET /api/applications` — lists applications for the authenticated foundation (supports `sortBy`, `sortDir`, `limit`, `offset`).
- `POST /api/applications` — submits a new application into an open cycle.
- `GET /api/applications/:id` — fetches a single application and its latest review summary.
- `POST /api/applications/:id/scores` — records a reviewer score revision. Before any reviewer score is persisted, `intake-api` verifies both exact organization ID matches and normalized applicant tax-ID (EIN) matches against the reviewer's declared conflict list, rejecting conflicted submissions with HTTP `409`.
- `GET /api/cycles` and `GET /api/cycles/:cycleId/rollup` — lists foundation cycles and daily submission counts.
- `GET /api/cycles/:cycleId/committee-agenda` — returns applications ready for committee deliberation.
- `POST /api/cycles/:cycleId/decisions/import` — imports a committee decision batch produced by `reviewer-cli build-decisions`.
- `POST /api/awards` and `POST /api/awards/:awardId/disburse` — creates approved awards and disburses scheduled tranches with idempotency keys.

## Docs

- [Release bar](docs/RELEASE-BAR.md)
- [Roadmap](docs/ROADMAP.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Decision records](docs/adr/)
