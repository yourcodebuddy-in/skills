# @outlay/api

The Outlay HTTP API and the payout worker. One SQLite database, receipts on disk.

## Running

```sh
node --env-file=.env --conditions=@outlay/source src/server.ts   # the API
node --env-file=.env --conditions=@outlay/source src/worker.ts   # the payout worker
```

Run one API process and one worker per database. Settings come from the environment (Node reads
`.env` itself with `--env-file`):

| Variable | Default | |
| --- | --- | --- |
| `PORT` | `8080` | |
| `DATABASE_PATH` | `outlay.db` | Created and migrated on start. |
| `RECEIPTS_DIR` | `receipts` | Where receipt files are kept. |
| `MAX_RECEIPT_BYTES` | `10485760` | Largest receipt upload (10 MB). |
| `BANK_API_URL` | | The bank's transfer API. The worker won't start without it. |
| `BANK_API_KEY` | | |
| `PAYOUT_INTERVAL_MINUTES` | `10` | How often the worker pays approved claims. |

## API

Every request except `GET /health` sends `Authorization: Bearer <token>`. Errors are JSON:
`{ "error": "<code>", "message": "<what to do>" }`.

| Method and path | Who | What |
| --- | --- | --- |
| `POST /claims` | anyone | Create a draft claim from a `ClaimPayload`. |
| `GET /claims?sort=&status=&mine=` | anyone | Employees see their own claims, managers and finance see the company's. `sort` is `newest` (default), `oldest`, `amount` or `employee`. |
| `GET /claims/:id` | as above | The claim, its lines and its history. |
| `POST /claims/:id/receipts?line=N` | the employee | Attach a receipt (PDF, JPEG, PNG or HEIC) to a line of a draft. Send the file as the body and its name in `X-Filename`. |
| `GET /claims/:id/receipts/:receiptId` | as for the claim | Download a receipt. |
| `POST /claims/:id/submit` | the employee | Check the claim against the policy and submit it. Answers 422 with the policy flags if it breaks the policy. |
| `DELETE /claims/:id` | the employee | Delete a draft or rejected claim. Its receipts are kept (ADR 0003). |
| `POST /claims/:id/approve` | managers, finance | Approve. A second approval, when needed, must come from finance. |
| `POST /claims/:id/reject` | managers, finance | Reject with `{ "reason": "..." }`. The employee can fix and resubmit it. |
| `POST /claims/:id/lines/:line/remove` | managers, finance | Take one line off a submitted claim, with a reason. |
| `GET /reports/monthly?month=YYYY-MM` | managers, finance | Approved and paid spending per category. Defaults to the current month. |
| `GET /exports/claims?from=&to=&format=` | finance | Every line of approved and paid claims in a date range, as `csv` (default) or `json`. |
| `PUT /rates/:day` | finance | The exchange rates for a day: `{ "rates": { "USD": 1.08 } }`, per unit of the company currency. |
| `GET /policy` | anyone | The company's resolved policy and the latest rates. |

## Payouts

Every `PAYOUT_INTERVAL_MINUTES` the worker sends one bank transfer per approved claim, for the claim's
approved total, with the claim number as the reference, and marks the claim paid. A claim whose
employee has no IBAN is skipped and logged, and tried again on the next run.
