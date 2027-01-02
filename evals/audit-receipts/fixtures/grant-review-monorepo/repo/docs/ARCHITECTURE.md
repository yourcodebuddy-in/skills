# Architecture

`grant-review-monorepo` separates pure domain rules, CLI workflows, and HTTP/SQLite persistence into three workspace packages.

## Package boundaries

- `packages/grant-core` (`@grant-review/core`) holds deterministic domain logic with zero runtime dependency on `apps/*`, `services/*`, or `node:sqlite`.
- `apps/reviewer-cli` (`@grant-review/reviewer-cli`) depends on `@grant-review/core` for packet formatting, conflict screening, and decision math. It never imports from `services/intake-api`.
- `services/intake-api` (`@grant-review/intake-api`) depends on `@grant-review/core` for shared validation, scoring, quorum, and money math.

## Service layering rules (`services/intake-api`)

Inside `services/intake-api`:

1. `src/db/` owns the SQLite schema, pragmas, and connection initialization.
2. `src/store/` owns all SQL queries and persistence operations. Store modules are the only layer permitted to import `node:sqlite` or prepare SQL statements directly.
3. `src/routes/` handles HTTP request parsing, authentication checks, domain calls, and JSON serialization. Route handlers must call `src/store/` repositories and never import `node:sqlite` or execute raw SQL directly.
4. `src/reports/` and `src/notify/` sit beside routes and consume plain domain objects.

## Quorum readiness rule

Applications enter committee deliberation once they satisfy the shared `@grant-review/core` quorum rule: at least three non-conflicted reviewer scores and a maximum score spread (highest minus lowest) of 25 points or less on the 0–100 rubric scale. Applications with wider disagreement are routed to tiebreaker review before committee voting.
