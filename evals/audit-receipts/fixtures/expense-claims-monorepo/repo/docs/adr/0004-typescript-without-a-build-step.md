# 4. TypeScript without a build step

Date: 2026-05-20
Status: accepted

## Context

We moved from JavaScript with JSDoc types to TypeScript. A build step for three workspaces slowed down
tests and made stack traces point at compiled files.

## Decision

- The CLI, the API and all tests run the `.ts` files directly with Node's type stripping (Node 24.2 or
  later). We only use syntax that can be erased: no enums, namespaces or parameter properties.
- Relative imports name the `.ts` file.
- `@outlay/policy` is compiled with `tsc` only to publish it. Its `exports` map has an `@outlay/source`
  condition that points at `src/`, and the workspaces run with `--conditions=@outlay/source`.
- `npm run typecheck` runs `tsc` over everything in CI.

## Consequences

The npm package and the source the workspaces test against can differ if the build is broken, so CI
builds the package and checks its contents on every change.
