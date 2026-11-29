# Quarterhour

Time tracking for small agencies. People log time against client projects, submit a timesheet each week, and a manager approves it. Once a month, approved billable time becomes one invoice per client, created in the accounting system and emailed to the client.

A busy workspace logs about 50,000 entries a month, and the invoicer bills that month in one run.

## Layout

| Path                | What it is                                                                                     |
| ------------------- | ---------------------------------------------------------------------------------------------- |
| `packages/timecalc` | `@quarterhour/timecalc`, published to npm: durations, rounding, amounts, weeks, CSV             |
| `apps/web`          | The web app and JSON API: accounts, workspaces, projects, entries, timesheets, the export API  |
| `services/invoicer` | The monthly job that reads approved time from the export API and sends invoices                |
| `docs/`             | Architecture, API reference, decision records, roadmap and our release bar                      |

How the parts fit together is in [docs/architecture.md](docs/architecture.md).

## Requirements

Node 22.18 or later. TypeScript runs directly through Node's type stripping, so there is no build step except for publishing `@quarterhour/timecalc` ([ADR 0001](docs/adr/0001-typescript-without-a-build.md)).

## Getting started

```sh
npm install
EXPORT_TOKEN=dev-token npm run start:web
```

The web app listens on port 3000 and keeps its data in `data/quarterhour.db`. Configuration is in [apps/web/README.md](apps/web/README.md) and [services/invoicer/README.md](services/invoicer/README.md).

## Tests

```sh
npm test
```

This links the workspaces into `node_modules` if they aren't there yet and runs every `*.test.ts` with `node --test`. Tests use only the standard library. `npm run typecheck` runs `tsc` over everything.

## How time is billed

- Durations are whole minutes. Money is whole cents.
- Weeks run Monday to Sunday. Submitting a week locks its entries.
- Only time in approved timesheets is billed, and only entries marked billable.
- Each invoice line is one day on one project. The day's minutes for that project are added up and rounded once, to 15 minutes by default ([ADR 0002](docs/adr/0002-round-per-day-and-project.md)).
- An invoice covers one calendar month, from its first day to its last.

## Releasing

`@quarterhour/timecalc` is published from `packages/timecalc` with `npm publish`, which builds `dist/` first. Update its `CHANGELOG.md` in the same pull request as the change. The web app and the invoicer are deployed from `main`.

Before a release, check the changes against [docs/RELEASE-BAR.md](docs/RELEASE-BAR.md).
