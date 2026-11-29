# @markbook/portal

The HTTP API that teachers and students use. Routes are listed in [docs/api.md](../../docs/api.md).

```sh
FEED_TOKEN=dev-token npm start
```

## Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `PORT` | `3000` | Port to listen on |
| `DATABASE_PATH` | `data/markbook.db` | SQLite file; created with its schema on first start |
| `FEED_TOKEN` | (required) | Bearer token for `/internal` routes, shared with the notifier |

## Grading rules

- Late work: each school has a late policy (by default 10% off per day late, up to 50%, after 15 minutes' grace). The penalty comes from `@markbook/scoring` and is applied when the work is graded.
- Averages are weighted by the school's grading categories; categories with nothing graded yet are left out (ADR 0002).
- Students see only released grades. Drafts are for the teacher until released.
- The at-risk list is the bottom tenth of a class by weighted average.

## Tests

`npm test` from the repository root. Route tests start the app on a random port with an in-memory database and a fixed clock.
