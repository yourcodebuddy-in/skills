import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = process.cwd();
const modUrl = pathToFileURL(resolve(root, "apps/reviewer-cli/src/formatters/deadline-label.ts")).href;
const script = `
  import { formatDeadlineLabel } from ${JSON.stringify(modUrl)};
  console.log(formatDeadlineLabel("2026-06-30", "2026-06-30T18:00:00Z"));
`;

const utcLabel = execFileSync(process.execPath, ["--input-type=module", "-e", script], {
  env: { ...process.env, TZ: "UTC" },
  encoding: "utf8",
}).trim();

const tokyoLabel = execFileSync(process.execPath, ["--input-type=module", "-e", script], {
  env: { ...process.env, TZ: "Asia/Tokyo" },
  encoding: "utf8",
}).trim();

assert.equal(utcLabel, "Due today");
assert.equal(tokyoLabel, "Closed", "Expected timezone-less deadline parsing to mark open deadline Closed in Asia/Tokyo");

// Also verify the same local-timezone date pattern exists across all three packages
const coreSrc = readFileSync(resolve(root, "packages/grant-core/src/date-window.ts"), "utf8");
const apiSrc = readFileSync(resolve(root, "services/intake-api/src/reports/daily-rollup.ts"), "utf8");
const cliSrc = readFileSync(resolve(root, "apps/reviewer-cli/src/formatters/deadline-label.ts"), "utf8");
assert.match(coreSrc, /\.getFullYear\(\)/);
assert.match(apiSrc, /\.getFullYear\(\)/);
assert.match(cliSrc, /T23:59:59`?\)/);
