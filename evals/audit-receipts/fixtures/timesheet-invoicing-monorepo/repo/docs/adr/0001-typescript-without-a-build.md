# 0001. TypeScript without a build step

- Status: accepted
- Date: 2026-01-12

## Context

We want types, but a build step for every package slows down tests and makes the code that runs differ from the code we read. Node 22.18 strips TypeScript types itself.

## Decision

- All code is TypeScript that Node can run as is: erasable syntax only (`erasableSyntaxOnly` in `tsconfig.base.json`), `.ts` extensions in relative imports, `import type` for types.
- Apps and services run their `.ts` files directly. `tsc` only checks types.
- `@quarterhour/timecalc` is published to npm, and Node won't strip types inside `node_modules`, so it is built to `dist/` when packed. Its exports map points npm users at `dist/` and points our own workspaces at `src/` through the custom condition `@quarterhour/source`, which every script in this repository passes to Node.

## Consequences

No watch mode or build cache. A syntax that can't be erased fails the type check. Anyone running a workspace by hand must pass `--conditions=@quarterhour/source`.
