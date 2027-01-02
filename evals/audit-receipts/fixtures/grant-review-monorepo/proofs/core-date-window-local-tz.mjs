import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const modUrl = pathToFileURL(resolve(process.cwd(), "packages/grant-core/src/date-window.ts")).href;
const script = `import { formatCycleDate } from ${JSON.stringify(modUrl)}; console.log(formatCycleDate("2026-06-30T02:30:00Z"));`;

const utcOut = execFileSync(process.execPath, ["--input-type=module", "-e", script], {
  env: { ...process.env, TZ: "UTC" },
  encoding: "utf8",
}).trim();

const laOut = execFileSync(process.execPath, ["--input-type=module", "-e", script], {
  env: { ...process.env, TZ: "America/Los_Angeles" },
  encoding: "utf8",
}).trim();

assert.equal(utcOut, "2026-06-30");
assert.equal(laOut, "2026-06-29", "Expected local-timezone getters to shift UTC date backward in America/Los_Angeles");
