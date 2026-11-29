# Shelfwise worker

The nightly jobs. Cron runs it once a night after the branches close:

```cron
30 22 * * *  cd /srv/shelfwise && npm run worker >> /var/log/shelfwise/worker.log 2>&1
```

| Job | What it does |
| --- | --- |
| `expire-holds` | Expires ready holds past their pickup date and passes the item to the next patron in line |
| `overdue-notices` | Queues a notice for each item that became overdue today |
| `bill-lost-items` | Bills loans 28 days overdue as lost and tells the catalogue |
| `send-notices` | Sends everything waiting in the outbox |

Each job is tried twice before the run reports it as failed, and one failing job doesn't stop the rest.
The run exits non-zero if any job failed, and pings `HEARTBEAT_URL` only if all of them succeeded.
