import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = process.cwd();
const adr = readFileSync(resolve(root, "docs/adr/0002-deterministic-sqlite-and-audit-trail.md"), "utf8");
assert.match(adr, /daily submission rollup.*compute calendar dates in UTC/i);

const modUrl = pathToFileURL(resolve(root, "services/intake-api/src/reports/daily-rollup.ts")).href;
const script = `
  import { buildDailySubmissionRollup } from ${JSON.stringify(modUrl)};
  const res = buildDailySubmissionRollup([{ submittedAt: "2026-06-30T02:30:00Z", requestedAmountCents: 100000 }]);
  console.log(res[0].day);
`;

const utcDay = execFileSync(process.execPath, ["--input-type=module", "-e", script], {
  env: { ...process.env, TZ: "UTC" },
  encoding: "utf8",
}).trim();

const laDay = execFileSync(process.execPath, ["--input-type=module", "-e", script], {
  env: { ...process.env, TZ: "America/Los_Angeles" },
  encoding: "utf8",
}).trim();

assert.equal(utcDay, "2026-06-30");
assert.equal(laDay, "2026-06-29", "Expected local-timezone bucketing in daily-rollup.ts to contradict ADR 0002");
