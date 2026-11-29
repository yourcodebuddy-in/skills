# 1. TypeScript without a build step

Date: 2025-09-22. Status: accepted.

## Context

We want type checking, but a build step for an API and a job runner means source maps, a `dist/` to keep in step, and a slower test loop. Node 22.18 runs TypeScript directly by stripping types.

## Decision

The portal and the notifier run their `.ts` files directly. We write only erasable syntax (no enums, namespaces or constructor parameter properties) and import files by their `.ts` names. `tsc --noEmit` checks types in CI.

`@markbook/scoring` is the exception, because its users install it from npm: it is built to `dist/` with declarations when packed. Inside the repo the `@markbook/source` export condition points at `src/`, so nothing needs building to run tests.

## Consequences

Node 22.18 is the oldest supported version. Syntax that needs a transform is caught by `erasableSyntaxOnly` in the type check.
