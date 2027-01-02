# Parcel Dispatch Service

Multi-depot parcel intake, postage rating, daily manifest dispatch, and carrier webhook service. Built on the Python 3 standard library so regional hubs can deploy it without external runtime dependencies.

## Quickstart

Initialize a local SQLite database and run the test suite:

```bash
python3 -m parcel_dispatch.cli --config config/default.json init-db
python3 -m unittest discover -s tests -v
```

Start the HTTP API server:

```bash
PARCEL_WEBHOOK_SECRET="replace-me" \
PARCEL_DEPOT_TOKENS='{"depot-north":"tok-north-01","depot-south":"tok-south-01"}' \
python3 -m parcel_dispatch.cli --config config/default.json serve
```

## Architecture Overview

Each regional hub runs one service instance backed by a local SQLite database (`docs/adr/0001-sqlite-wal-storage.md`). Every depot authenticates with its own Bearer token and operates on its own parcels, manifests, and billing ledger.

Key modules:

- `parcel_dispatch/server.py` — HTTP API routing and request handling
- `parcel_dispatch/dispatch.py` — daily manifest creation, CSV exports, and depot reconciliation
- `parcel_dispatch/pricing.py` — parcel postage and surcharge tariff engine
- `parcel_dispatch/webhooks.py` — HMAC-SHA256 carrier delivery and loss-claim webhook processor
- `parcel_dispatch/reports.py` — depot billing reports and manifest surcharge estimates
- `parcel_dispatch/cli.py` — command-line tooling for hub operators

## Postage Tariffs

Weights are recorded in grams and amounts in integer cents:

| Service tier | Base (up to 1,000 g) | Additional started kg |
| --- | --- | --- |
| `standard` | $5.50 (550 c) | $1.50 (150 c) |
| `express` | $11.00 (1,100 c) | $2.80 (280 c) |
| `overnight` | $22.00 (2,200 c) | $4.50 (450 c) |

Additional surcharges:

- **Overweight:** Base rate covers up to 1,000 g; each additional started kilogram (rounded up to the next whole kg) adds the tier's per-kg rate.
- **Remote postal zones:** Postcodes starting with `IV`, `HS`, `KW`, `ZE`, or `BT` add $3.50 (350 c).
- **Fragile handling:** Marking a parcel fragile adds $2.50 (250 c).

## HTTP API

All endpoints except `/health` and `/webhooks/carrier` require `Authorization: Bearer <depot-token>`.

- `GET /health` — liveness probe
- `GET /parcels?status=&sort_by=&sort_dir=&limit=&offset=` — list parcels for the authenticated depot
- `POST /parcels` — register a parcel and compute postage
- `GET /parcels/<tracking_code>` — fetch a single parcel
- `POST /parcels/<tracking_code>/cancel` — cancel a pending parcel
- `POST /manifests/dispatch` — group pending parcels into a carrier manifest
- `GET /manifests/<manifest_id>/export` — download manifest CSV
- `GET /reports/billing?format=json|text` — depot billing summary and adjustments
- `POST /webhooks/carrier` — signed carrier event webhook (`X-Carrier-Signature`)

### Rate Limiting

The HTTP server enforces a per-depot sliding-window rate limit configured by `rate_limit_per_minute` (default `60` requests per minute per depot). Depots exceeding the configured limit receive `429 Too Many Requests` with a `Retry-After` header.

## CLI Commands

- `init-db` — create or verify SQLite tables
- `import-csv <path> --depot <depot_id>` — bulk-import parcels from CSV
- `export-manifest <manifest_id> --depot <depot_id> --out <path>` — write a manifest CSV file
- `reconcile --depot <depot_id>` — verify parcel, manifest, and billing totals in read-only mode
- `serve` — run the HTTP API server
