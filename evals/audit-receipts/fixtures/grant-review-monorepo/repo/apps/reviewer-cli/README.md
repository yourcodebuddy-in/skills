# @grant-review/reviewer-cli

CLI for screening reviewer packets, validating offline CSV score sheets, exporting review briefings, and building committee decision batches.

## Commands

### `check-conflicts <packet.json> [--strict] [--json]`

Checks reviewer assignments against declared organization IDs and normalized EINs. Passing `--strict` causes `check-conflicts` to exit with status code `2` whenever at least one conflict is found.

### `import-scores <scores.csv>`

Reads a CSV score sheet (`application_id,reviewer_id,impact,feasibility,stewardship,equity,comment`) and emits validated `ReviewScore[]` JSON.

### `export-packet <packet.json> --format <csv|markdown>`

Renders a review packet using the matching `@grant-review/core` formatter subpath.

### `build-decisions <packet.json> --budget-cents <cents>`

Ranks applications that meet quorum and generates a committee decision batch JSON file for import into `@grant-review/intake-api`.
