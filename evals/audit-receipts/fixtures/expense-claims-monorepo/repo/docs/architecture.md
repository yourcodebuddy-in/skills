# Architecture

Outlay is one repository with three workspaces. They share TypeScript config and run on Node 24 with
type stripping, so nothing is compiled except the npm package.

```text
apps/cli ──────┐
               ├──> packages/policy (@outlay/policy)
services/api ──┘
```

## The library

`@outlay/policy` has no runtime dependencies and knows nothing about HTTP, SQLite or the CLI. It must
never import from `apps/` or `services/`. Its public API is what `src/index.ts` exports, and it follows
semantic versioning: customers install it from npm.

Inside the repository, the CLI and the API load the library's TypeScript source through the
`@outlay/source` export condition (`node --conditions=@outlay/source`). The published package ships
the compiled `dist/` folder instead.

## The API

`services/api` is layered. Imports go one way only:

```text
routes/ ──> services/ ──> store/ ──> db.ts
```

- `routes/` parse requests, check who may do what, and shape responses.
- `services/` hold work that spans several tables or talks to the outside world (notifications).
- `store/` is the only code that runs SQL. A store module never imports from `services/` or `routes/`.
- `payouts/` is the worker's code. It uses `store/` the same way routes do.

Every route except `GET /health` needs an API token. Every query that reads a claim, a receipt or a
person is scoped to the caller's company.

## The CLI

`apps/cli` talks to the API over HTTP and uses `@outlay/policy` to check a claim file before sending
it. It shares the claim shapes (`ClaimPayload`, `ClaimSummary`) with the API through the library's
types.
