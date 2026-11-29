# Configuration

Both processes read environment variables when they start.

## Desk

| Variable | Default | Meaning |
| --- | --- | --- |
| `PORT` | `4100` | Port the desk listens on |
| `DATABASE_PATH` | `shelfwise.db` | The shared SQLite file |
| `TIME_ZONE` | `America/Chicago` | The consortium's time zone, used for every calendar date |
| `CATALOG_URL` | `http://localhost:4300` | The consortium catalogue, used to add titles by ISBN |
| `SESSION_HOURS` | `10` | How long a staff sign-in lasts |

## Worker

| Variable | Default | Meaning |
| --- | --- | --- |
| `DATABASE_PATH` | `shelfwise.db` | The shared SQLite file |
| `TIME_ZONE` | `America/Chicago` | As for the desk |
| `GATEWAY_URL` | required | The messaging gateway that sends email and text messages |
| `GATEWAY_TOKEN` | required | Bearer token for the gateway |
| `CATALOG_URL` | `http://localhost:4300` | The catalogue, told when an item is billed as lost |
| `HEARTBEAT_URL` | none | Pinged after a run in which every job succeeded |

The worker stops at start-up, naming the variable, if a required one is missing.
