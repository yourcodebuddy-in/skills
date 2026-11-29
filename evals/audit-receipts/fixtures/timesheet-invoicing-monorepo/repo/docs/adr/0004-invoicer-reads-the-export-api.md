# 0004. The invoicer reads approved time through the export API

- Status: accepted
- Date: 2026-07-08

## Context

The invoicer needs approved entries with their rates and clients. It could open the web app's SQLite file, but that ties it to the web app's schema and to running on the same machine.

## Decision

The invoicer reads approved time only through `GET /api/export/approved`, with a shared export token. It keeps its own jobs in its own SQLite file. The response shape is `ExportPage` in `@quarterhour/timecalc`, which both sides import.

## Consequences

The web app can change its schema freely as long as the export keeps its shape. The invoicer can run anywhere that can reach the web app.
