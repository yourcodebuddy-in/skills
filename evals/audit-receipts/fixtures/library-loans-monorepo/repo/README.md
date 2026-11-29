# Shelfwise

Circulation for the Shelfwise library consortium: the desk app staff use to check items out and in,
the nightly worker that expires holds and sends notices, and the package of circulation rules both of
them use.

Shelfwise is built for a consortium of up to 12 libraries, with about 400,000 items, 120,000 patrons
and up to 50,000 active holds at a time. Each library's patrons, loans, holds and fines are its own:
staff only ever see those of the library they work for.

## Layout

| Path | What it is |
| --- | --- |
| `packages/circulation` | `@shelfwise/circulation`, published to npm: loan rules, fines, eligibility, hold queues, the shared schema |
| `apps/desk` | The desk app, a small server-rendered web app for staff |
| `services/worker` | The nightly jobs, run from cron |
| `docs/` | Architecture, configuration, decisions (`docs/adr/`), the roadmap and our release bar |

## Running it

Node 24 runs the TypeScript directly, so there is no build step outside the published package.

```sh
npm install
npm test
DATABASE_PATH=shelfwise.db npm run desk
DATABASE_PATH=shelfwise.db GATEWAY_URL=... GATEWAY_TOKEN=... npm run worker
```

`docs/configuration.md` lists every setting.

## Loans, fines and holds

- Books are lent for 21 days, DVDs and magazines for 7, kits for 14. A due date that falls on a day the
  branch is closed moves to the next day it is open.
- Fines are charged only for days the branch was open (`docs/adr/0003-fines-count-open-days.md`), up to
  a cap per item. A patron who owes $10.00 or more can't borrow until they pay some of it.
- A loan 28 days overdue is billed as lost: the replacement cost plus $5.00 processing.
- Holds are filled in the order they were placed. `docs/holds-and-notices.md` covers pickup and notices.

## Privacy

Check-in clears the borrower from the loan, so the loans table keeps no borrowing history: a returned
loan doesn't say who had the item. A fine keeps its own record of the patron it was charged to.

## Contributing

Work on a branch and open a pull request; CI runs the type check and the tests. Reviewers work from
`docs/RELEASE-BAR.md`.
