# API

JSON over HTTP. Requests with a body send `content-type: application/json`; other writes get a 415. Errors look like `{ "error": "what was wrong" }`. When an entry doesn't validate, the 400 also has `issues`: `[{ "field": "date", "message": "…" }]`.

Sign-in is a session cookie (`qh_session`, HttpOnly, SameSite=Strict) set by sign-up and sign-in. Sessions last `SESSION_DAYS` days.

## Accounts and workspaces

| Request                                   | Who            | Does                                                      |
| ----------------------------------------- | -------------- | --------------------------------------------------------- |
| `POST /api/signup` `{ email, password }`  | anyone         | Creates an account and signs in. Password: 10+ characters |
| `POST /api/login` `{ email, password }`   | anyone         | Signs in                                                  |
| `POST /api/logout`                        | signed in      | Ends the session                                          |
| `POST /api/workspaces` `{ name }`         | signed in      | Creates a workspace; you become its manager               |
| `POST /api/workspaces/:id/members`        | manager        | Adds an existing account: `{ email, role }`               |

## Projects

| Request                                            | Who     | Does                                                                     |
| -------------------------------------------------- | ------- | ------------------------------------------------------------------------ |
| `GET /api/workspaces/:id/projects`                 | member  | Lists projects                                                           |
| `POST /api/workspaces/:id/projects`                | manager | `{ name, clientName, clientEmail, hourlyRateCents }`                     |
| `POST /api/workspaces/:id/projects/:project/archive` | manager | Archives a project; no new time can be logged to it                    |

## Entries

| Request                                       | Who                 | Does                                              |
| --------------------------------------------- | ------------------- | ------------------------------------------------- |
| `GET /api/workspaces/:id/entries?week=DAY`    | member              | Your entries in the week holding DAY (default today) |
| `POST /api/workspaces/:id/entries`            | member              | Logs time                                         |
| `PATCH /api/workspaces/:id/entries/:entry`    | owner or manager    | Changes an entry                                  |
| `DELETE /api/workspaces/:id/entries/:entry`   | owner or manager    | Deletes an entry                                  |

The week's list takes two optional filters: `project=ID` and `q=TEXT`, which matches entries whose description contains the text (up to 100 characters, any case).

An entry is `{ date, minutes, projectId, description?, billable? }`. Instead of `minutes` you can send `duration` as people type it: `"1:30"`, `"1.5"` or `"1h 30m"`. `billable` defaults to `true`. An entry is at most 24 hours. Entries in a submitted week can't be added, changed or deleted (409).

## Timesheets

| Request                                                 | Who     | Does                                                  |
| ------------------------------------------------------- | ------- | ----------------------------------------------------- |
| `POST /api/workspaces/:id/timesheets/:monday/submit`    | member  | Submits your week; it must have entries              |
| `GET /api/workspaces/:id/timesheets?status=submitted`   | manager | Lists timesheets by status (`submitted`, `approved`) |
| `POST /api/workspaces/:id/timesheets/:sheet/approve`    | manager | Approves a submitted timesheet                       |

When `NOTIFY_WEBHOOK_URL` is set, submitting and approving post `{ type, workspaceId, timesheetId, userEmail, weekStart }` to it.

## Reports

`GET /api/workspaces/:id/reports/hours?from=DAY&to=DAY` (manager): minutes and billable minutes per person and project, for `from <= date < to`.

## Export

`GET /api/export/approved?workspace=ID&from=DAY&to=DAY&offset=0&limit=500`

For the invoicer. Send the export token as `authorization: Bearer <EXPORT_TOKEN>`. Returns an `ExportPage` (see `@quarterhour/timecalc`): `{ entries: ApprovedEntry[], nextOffset }`, with entries in approved timesheets only, oldest first.

- `from` is the first day included. `to` is the first day after the range, so a month is `from=2026-03-01&to=2026-04-01`.
- `limit` is at most 1000. `nextOffset` is `null` on the last page.
