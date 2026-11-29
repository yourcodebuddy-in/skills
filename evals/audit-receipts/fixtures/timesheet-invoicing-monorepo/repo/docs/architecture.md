# Architecture

```text
            ┌──────────────────────┐
            │ @quarterhour/timecalc │   pure functions, no I/O
            └──────────┬───────────┘
          ┌────────────┴────────────┐
┌─────────▼────────┐  export API  ┌─▼─────────────────┐
│     apps/web     │◄─────────────│ services/invoicer │──► accounting API
│ routes → store → │   (HTTP)     │  jobs (own SQLite)│──► mail API
│      SQLite      │              └───────────────────┘
└──────────────────┘
```

## packages/timecalc

Durations, rounding, amounts, weeks, validation and CSV. Every function is pure. It depends on nothing, and nothing in it imports from `apps/` or `services/`. The types of the export API (`ApprovedEntry`, `ExportPage`) live here, so the web app and the invoicer share one definition.

## apps/web

A `node:http` server with a small router.

- `src/routes/` handles requests: it checks who is asking, validates input and shapes responses.
- `src/store/` holds every SQL statement. Routes call store functions and never prepare statements or open connections themselves. `src/db.ts` opens the one connection and creates the schema.
- Store modules may import each other's types freely. A runtime import between store modules goes one way only: `timesheets` uses `entries`, never the reverse.
- Pages are rendered on the server with the `html` tag in `src/html.ts`, which escapes every interpolated value.

Access is by workspace. Every route under `/api/workspaces/:workspace` looks up the caller's membership of that workspace first; someone outside it gets a 404. Members manage their own entries; managers can also manage their members' entries, projects and approvals.

## services/invoicer

A loop that polls once an hour. On each poll it queues last month for every workspace it bills (a job per workspace and month, kept in its own SQLite file) and runs the jobs that are due. A job reads approved time from the web app's export API, builds one invoice per client, creates each in the accounting system and emails it.

It never opens the web app's database ([ADR 0004](adr/0004-invoicer-reads-the-export-api.md)).

## Decisions

| ADR                                                     | Decision                                               |
| ------------------------------------------------------- | ------------------------------------------------------ |
| [0001](adr/0001-typescript-without-a-build.md)          | TypeScript without a build step                        |
| [0002](adr/0002-round-per-day-and-project.md)           | Round billed time once per day and project             |
| [0003](adr/0003-entries-are-soft-deleted.md)            | Entries are soft-deleted                               |
| [0004](adr/0004-invoicer-reads-the-export-api.md)       | The invoicer reads approved time through the export API |
