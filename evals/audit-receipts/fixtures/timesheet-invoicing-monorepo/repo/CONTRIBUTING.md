# Contributing

- Branch from `main` and open a pull request. One behaviour per pull request.
- Run `npm test` and `npm run typecheck` before you push. CI runs both.
- Write TypeScript that Node can strip: no `enum`, `namespace` or constructor parameter properties, and `import type` for types.
- Import across workspaces by package name (`@quarterhour/timecalc`), never by relative path.
- A change to `@quarterhour/timecalc` that users can see goes in its `CHANGELOG.md`, with the version bumped as semantic versioning says.
- A new pattern that other code will copy, such as a new way to reach the database or a new service boundary, gets a short ADR in `docs/adr/`.
