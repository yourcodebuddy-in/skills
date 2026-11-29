# Markbook

A gradebook for secondary schools. Teachers set assignments and grade them, students hand work in and see their grades, guardians get a daily email of new grades, and every night each school's term grades go to its district's student information system.

Markbook is sized for one school of up to 1,500 students. A term has about 45,000 graded submissions across all classes, and the nightly export covers the whole school.

## What's here

| Path | What it is |
| --- | --- |
| `packages/scoring` | `@markbook/scoring`, our grade calculations, published to npm for other school tools to use |
| `apps/portal` | `@markbook/portal`, the HTTP API teachers and students use |
| `services/notifier` | `@markbook/notifier`, the job that emails guardians and writes the term export |
| `docs/` | Architecture, API, roadmap, release bar and decision records |

The portal and the notifier both use `@markbook/scoring`, and they share its `FeedItem` type: the portal's `/internal/feed` returns released grades in that shape and the notifier reads them.

## Running it

You need Node 22.18 or later. There is no build step: Node runs the TypeScript directly (ADR 0001).

```sh
npm install
npm test
FEED_TOKEN=dev-token npm run start:portal
PORTAL_URL=http://localhost:3000 FEED_TOKEN=dev-token MAIL_API_URL=http://localhost:8025/send MAIL_API_KEY=dev SCHOOL_IDS=1 npm run start:notifier
```

`npm test` links the workspaces into `node_modules` (so they import each other by name) and runs every package's tests with `node --test`. On a machine without the registry, `node scripts/link-workspaces.mjs && node --conditions=@markbook/source --test` does the same without installing.

Each app's README lists its settings.

## Docs

- [Architecture](docs/architecture.md): how the pieces fit and which way dependencies point
- [API](docs/api.md): the portal's routes
- [Roadmap](docs/ROADMAP.md)
- [Release bar](docs/RELEASE-BAR.md): what stops a release
- [Decision records](docs/adr/)
- [Contributing](CONTRIBUTING.md)

## Licence

`@markbook/scoring` is MIT. The portal and the notifier are not published.
