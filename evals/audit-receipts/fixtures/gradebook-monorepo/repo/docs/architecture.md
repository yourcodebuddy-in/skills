# Architecture

Markbook is an npm workspaces monorepo with three packages.

```text
packages/scoring   @markbook/scoring   pure functions, no I/O, published to npm
apps/portal        @markbook/portal    HTTP API over SQLite (node:http, node:sqlite)
services/notifier  @markbook/notifier  scheduled jobs; reads the portal over HTTP
```

Both the portal and the notifier depend on `@markbook/scoring`. Neither depends on the other: the notifier talks to the portal only through its `/internal` routes (ADR 0004).

## The scoring package

Every function is pure: no I/O, no clock, no globals. Modules may import each other's types freely, since type imports are erased when Node strips types; a runtime import between two modules goes one way only. `index.ts` is the package's main entry; `report.ts` is the `./report` entry.

The package is consumed from source inside this repo (the `@markbook/source` export condition) and from `dist/` when published.

## The portal

```text
server.ts            starts the HTTP server
app.ts               routing table and error handling
routes/              one module per area; parse input, check access, call the store
access.ts, auth.ts   who the caller is and what they may see
store/               SQL, one module per table or query area
db.ts                the connection and schema
grading/             grading rules that belong to the portal, not the package
```

Dependencies point one way: `routes/` → `access.ts` and `auth.ts` → `store/` → `db.ts`. Store modules import only `db.ts`, other store modules and types; they don't import from `routes/`, `auth.ts` or `access.ts`. Only `store/` and `db.ts` run SQL.

Access is checked in routes through `access.ts`. Anything a caller may not see is a 404, so ids don't reveal what exists.

Points are stored as awarded, after any late penalty, along with the penalty percentage. Percentages and letters are worked out when they're read.

## The notifier

`main.ts` checks every minute whether today's jobs have run, and runs them after `RUN_HOUR` in the school's time zone:

- **Digest** (`worker.ts`): reads the feed from its saved cursor, builds the day's emails (`digest.ts`) and pass-mark alerts (`alerts.ts`), and sends them. Each email has a key; keys that were sent are recorded in the state database, so a run that fails part way can be repeated without sending anything twice. The cursor moves only once everything has gone.
- **Term export** (`export.ts`): for each school in `SCHOOL_IDS`, reads `/internal/export`, builds the gradebook with `buildGradebook` and writes one CSV.

The notifier's state (cursor, sent keys, last run dates) is a small SQLite file of its own.
