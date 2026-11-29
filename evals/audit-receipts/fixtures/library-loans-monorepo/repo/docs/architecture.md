# Architecture

```text
apps/desk ───────┐
                 ├──> @shelfwise/circulation  (rules, types, schema)
services/worker ─┘
        │
        └── both open the same SQLite database (docs/adr/0001-one-database.md)
```

`@shelfwise/circulation` imports nothing from the apps or services. It holds the rules both of them
apply, the shapes they share (`Member`, `Hold`, the notice payloads) and the schema.

## The desk app

```text
src/server.ts      routing, sign-in check, error pages
src/routes/        one file per area; reads the request, calls the store, renders a view
src/store/         every SQL statement the desk runs
src/views/         HTML, built with the html tag in views/html.ts, which escapes every value
```

Routes don't run SQL or open the database: they call `src/store/`, and only `src/store/` and
`src/db.ts` touch SQLite. That keeps the queries, and the library scoping in them, in one place.

Every store function that looks a record up by something the request supplies (a card number, a
barcode, an id in the URL) takes the staff member's `libraryId`. Functions that take a member or item
id, such as `loans.listOpenForMember`, expect an id the route has already loaded through one of those
library-scoped lookups.

Type-only imports (`import type`) are erased when Node strips the types, so they don't count as
dependencies between modules. The views import the `Staff` type from `auth.ts` this way.

## The worker

`src/run.ts` runs the jobs named in `src/schedule.ts`, loading each from `src/jobs/<name>.ts`. Jobs run
SQL directly; there is no store layer, as each job is one or two queries. A job that throws is tried
once more, and a failed job doesn't stop the ones after it.

## Notices

The desk never sends a message itself. It writes a row to the `outbox` table in the same transaction
as the change that caused it, and the worker's `send-notices` job sends what is waiting
(`docs/adr/0005-notices-through-the-outbox.md`).
