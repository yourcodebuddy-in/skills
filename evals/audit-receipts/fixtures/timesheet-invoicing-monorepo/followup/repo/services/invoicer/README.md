# @quarterhour/invoicer

Bills approved time once a month. For each workspace it serves, it reads last month's approved entries from the web app's export API, makes one invoice per client, creates the invoice in the accounting system and emails the client a link to it.

```sh
npm start          # poll forever
npm run once       # poll once and exit, for cron
```

## How a month is billed

- From `BILLING_DAY` of each month on, a poll queues the previous calendar month for every workspace in `WORKSPACE_IDS`, so managers have until then to approve the month's last timesheets. A workspace and month is billed by one job, once; time approved after that isn't picked up again.
- An invoice covers the whole month, from its first day to its last.
- Billable entries become invoice lines with `billableLines` from `@quarterhour/timecalc`: one line per day and project, rounded once.
- Clients with nothing billable get no invoice.
- A job that fails is retried on a later poll, up to 5 attempts, and its error is kept with the job.

## Configuration

| Variable             | Default            | Meaning                                                 |
| -------------------- | ------------------ | ------------------------------------------------------- |
| `EXPORT_URL`         | (required)         | Base URL of the web app                                 |
| `EXPORT_TOKEN`       | (required)         | The web app's `EXPORT_TOKEN`                             |
| `ACCOUNTING_URL`     | (required)         | Accounting API base URL                                 |
| `ACCOUNTING_KEY`     | (required)         | Accounting API key                                      |
| `MAIL_URL`           | (required)         | Mail API base URL                                       |
| `MAIL_KEY`           | (required)         | Mail API key                                            |
| `MAIL_FROM`          | (required)         | Sender address for invoice emails                       |
| `WORKSPACE_IDS`      | (required)         | Comma-separated workspace ids to bill                   |
| `DATABASE_PATH`      | `data/invoicer.db` | Where jobs are kept                                     |
| `POLL_SECONDS`       | `3600`             | Time between polls                                      |
| `BILLING_DAY`        | `5`                | Day of the month (UTC) from which last month is billed  |
| `REQUEST_TIMEOUT_MS` | `30000`            | How long to wait for each export, accounting or mail API call |
| `ROUNDING_INCREMENT` | `15`               | Billing step in minutes                                 |
| `ROUNDING_MODE`      | (timecalc default) | `nearest`, `up` or `down`                               |
