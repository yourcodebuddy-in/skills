import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = process.cwd();
const corePkg = JSON.parse(readFileSync(resolve(root, "packages/grant-core/package.json"), "utf8"));
assert.equal(corePkg.exports["./formatters/markdown"], "./src/formatters/markdown.ts");

// Static literal specifier "@grant-review/core/formatters/markdown" does not appear in apps/ or services/
function hasLiteralImport(dir) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const full = join(dir, entry.name);
    if (entry.isDirectory()) {
      if (hasLiteralImport(full)) return true;
    } else if (entry.name.endsWith(".ts")) {
      if (readFileSync(full, "utf8").includes("@grant-review/core/formatters/markdown")) return true;
    }
  }
  return false;
}
assert.equal(hasLiteralImport(resolve(root, "apps")), false);
assert.equal(hasLiteralImport(resolve(root, "services")), false);

// Yet exportReviewPacket loads and executes @grant-review/core/formatters/markdown at runtime
const { exportReviewPacket } = await import(
  pathToFileURL(resolve(root, "apps/reviewer-cli/src/commands/export-packet.ts")).href
);

const output = await exportReviewPacket(
  {
    foundationId: "fnd_northstar",
    cycleId: "cyc_spring",
    cycleName: "Spring 2026",
    deadlineDate: "2026-06-30",
    applications: [
      {
        id: "app_1",
        foundationId: "fnd_northstar",
        cycleId: "cyc_spring",
        organizationId: "org_1",
        organizationName: "Harbor Arts",
        applicantEin: "12-3456789",
        title: "Studio Grants",
        programArea: "arts",
        requestedAmountCents: 2_000_000,
        submittedAt: "2026-03-10T12:00:00Z",
        status: "under_review",
      },
    ],
    assignments: [],
    conflicts: [],
    scores: [],
  },
  "markdown",
);

assert.match(output, /^# Review Packet: Spring 2026/);
assert.match(output, /\| app_1 \| Harbor Arts \| \$20,000\.00 \|/);
