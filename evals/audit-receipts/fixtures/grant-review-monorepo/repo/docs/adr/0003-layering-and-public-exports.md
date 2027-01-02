# ADR 0003: Layering Boundaries and Public Package Exports

- **Status:** Accepted
- **Date:** 2026-02-19

## Context

`@grant-review/core` is published to npm for partner integrations and shared by both workspace consumers. We need predictable runtime boundaries inside the service and clean module graphs inside the published library.

## Decision

1. **Service route-to-store boundary:** Inside `services/intake-api`, HTTP handlers under `src/routes/` must interact with SQLite exclusively through repository functions in `src/store/`. Route modules must never import `node:sqlite` or execute SQL queries directly.
2. **Type-only sibling edges in `@grant-review/core`:** Runtime circular imports between modules are disallowed, but `import type` edges between closely related domain modules inside `packages/grant-core/src/` (such as `rubric.ts` referencing `ScoreSummary` from `scoring.ts`) are explicitly permitted because Node's native type stripping erases them completely at runtime.
3. **Formatter subpath exports:** `@grant-review/core` publishes `./formatters/csv` and `./formatters/markdown` as dedicated subpath exports so CLI and partner integrations can load formatters dynamically by allowlisted format name.

## Consequences

- Store modules remain the single place for SQL parameterization and query structure.
- TypeScript's `verbatimModuleSyntax: true` enforces that type-only edges stay erased at runtime.
