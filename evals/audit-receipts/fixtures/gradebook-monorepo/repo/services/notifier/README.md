# @markbook/notifier

Two daily jobs, run after `RUN_HOUR` in the school's time zone:

- **Guardian emails.** Reads grades released since the last run from the portal's feed and emails guardians their new grades (ADR 0003), plus an alert for each grade under the pass mark.
- **Term export.** For each school in `SCHOOL_IDS`, writes `<school id>-<date>.csv` to `EXPORT_DIR` with each student's number, name, weighted average and letter, for the district's student information system.

```sh
PORTAL_URL=http://localhost:3000 FEED_TOKEN=dev-token MAIL_API_URL=http://localhost:8025/send MAIL_API_KEY=dev SCHOOL_IDS=1 npm start
```

## Settings

| Variable | Default | Meaning |
| --- | --- | --- |
| `PORTAL_URL` | (required) | The portal's base URL |
| `FEED_TOKEN` | (required) | The portal's `FEED_TOKEN` |
| `MAIL_API_URL` | (required) | Our mail provider's send endpoint |
| `MAIL_API_KEY` | (required) | Its API key |
| `MAIL_FROM` | `grades@markbook.example` | Sender address |
| `PASS_MARK` | `60` | Alert guardians when a grade is under this percentage |
| `TIME_ZONE` | `Europe/London` | The school's time zone, for the run hour and the date |
| `RUN_HOUR` | `17` | Hour of the day after which the jobs run |
| `SCHOOL_IDS` | (none) | Comma-separated schools to export |
| `STATE_PATH` | `data/notifier.db` | The notifier's own SQLite state |
| `EXPORT_DIR` | `exports` | Where term exports are written |
| `REQUEST_TIMEOUT_MS` | `10000` | Timeout for calls to the portal and the mail API |
| `CHECK_EVERY_MS` | `60000` | How often to check whether a job is due |

## Delivery

Every email has a key, and sent keys are recorded, so a failed run can simply run again: it sends only what didn't go. The feed cursor moves on only after every email from a run has been sent.
