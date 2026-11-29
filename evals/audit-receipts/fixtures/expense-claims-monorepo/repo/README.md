# Outlay

Expense claims for small companies. Employees put their receipts in a claim, managers approve it, and
Outlay pays the money back to the employee's bank account.

Outlay is built for companies of up to 2,000 employees and 100,000 claim lines a year.

## What's in this repository

| Folder | What it is |
| --- | --- |
| `packages/policy` | `@outlay/policy`, published to npm. Policy checks, money and currency helpers, CSV. Customers use it in their own HR and finance tools. |
| `apps/cli` | `outlay`, the command line app employees and finance staff use to submit, list and export claims. |
| `services/api` | The HTTP API and the payout worker. Stores everything in SQLite. |
| `docs` | Architecture, decision records, the roadmap and the release bar. |

## Running it

You need Node 24.2 or later. There is no build step for local work: Node runs the TypeScript directly.

```sh
npm ci
npm test
```

Start the API and the payout worker in two terminals:

```sh
cd services/api
node --env-file=.env --conditions=@outlay/source src/server.ts
node --env-file=.env --conditions=@outlay/source src/worker.ts
```

`services/api/README.md` lists the settings, and `apps/cli/README.md` shows how to use the CLI.

## How a claim moves

1. An employee creates a draft claim with one or more expense lines, and attaches receipts.
2. They submit it. The API checks it against the company's policy (`@outlay/policy`): dates, daily
   limits, and receipts for anything over 25.00.
3. A manager approves or rejects it, and can remove single lines first. Claims of 500.00 or more also
   need a second approval from someone in finance.
4. The payout worker pays approved claims to the employee's bank account every 10 minutes.

Every change of status is recorded in the claim's history.

## Receipts

Receipts are stored on disk, named by the SHA-256 of their content. Uploading the same receipt file twice
stores it once. Receipts stay for seven years, even when the claim is deleted (see
[ADR 0003](docs/adr/0003-keep-receipts-for-seven-years.md)).

## Money

Amounts are integers in the currency's minor unit (cents for EUR). A line in another currency is
converted to the company currency at the rate for the day the expense was incurred, when the claim is
submitted. See [ADR 0001](docs/adr/0001-money-as-integer-minor-units.md).

## Contributing

Read [docs/architecture.md](docs/architecture.md) before changing code, and
[docs/REVIEWING.md](docs/REVIEWING.md) before reviewing. Releases follow
[docs/RELEASE-BAR.md](docs/RELEASE-BAR.md).
