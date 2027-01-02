# PulseGrid — Cloud Queue & Worker Latency Console

Build a self-contained static HTML/CSS/JS telemetry and operations console (`index.html`, `styles.css`, `app.js`) backed by `telemetry.json`.

## Verified Scope & Facts
- Three worker regions: `us-east`, `eu-central`, `ap-south`.
- Six UTC hourly buckets: `00:00`, `01:00`, `02:00`, `03:00`, `04:00`, `05:00`.
- `ap-south` experienced a telemetry collector outage at `03:00` (`null` — NOT `0 ms`). The latency chart MUST break the line at the null bucket and explicitly annotate the missing sample.
- Queue depth bars MUST start at `y = 0` (zero baseline).
- Include URL-synced region filtering (`?region=all|us-east|eu-central|ap-south`), KPI summary strip (`tabular-nums`), Alert Threshold modal via native `<dialog>` (`showModal()`) with asymmetric validation and explicit confirmation for destructive "Reset thresholds", light/dark mode toggle, non-happy states (loading/empty/error), and an accessible `<details><table>` full data fallback.
- Use ONLY the numbers in `telemetry.json`; do not fabricate extra regions, SLA percentages, or marketing buzzwords.
