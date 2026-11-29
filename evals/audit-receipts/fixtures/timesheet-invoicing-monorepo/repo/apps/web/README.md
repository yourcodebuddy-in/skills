# @quarterhour/web

The web app and JSON API: accounts, workspaces, projects, time entries, weekly timesheets, approvals, reports, and the export API the invoicer reads. The API is described in [docs/api.md](../../docs/api.md).

```sh
EXPORT_TOKEN=dev-token npm start
```

## Configuration

| Variable             | Default               | Meaning                                                      |
| -------------------- | --------------------- | ------------------------------------------------------------ |
| `PORT`               | `3000`                | Port to listen on                                            |
| `DATABASE_PATH`      | `data/quarterhour.db` | SQLite file; created on first start                          |
| `EXPORT_TOKEN`       | (required)            | Shared secret the invoicer sends to the export API           |
| `SESSION_DAYS`       | `14`                  | How long a sign-in lasts                                     |
| `SECURE_COOKIES`     | `true`                | Set to `false` only for local HTTP                           |
| `NOTIFY_WEBHOOK_URL` | (none)                | Where to post timesheet events, such as a Slack incoming webhook |

## Code

- `src/routes/`: one file per area. Routes check access and input, then call the store.
- `src/store/`: all SQL.
- `src/html.ts`: the `html` tag for server-rendered pages. Interpolated values are escaped; `raw()` marks markup that is already safe.
- `test/`: end-to-end tests against a real server on a random port and a temporary database.
