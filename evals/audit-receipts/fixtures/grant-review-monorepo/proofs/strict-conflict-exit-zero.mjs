import assert from "node:assert/strict";
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = process.cwd();
const rootReadme = readFileSync(resolve(root, "README.md"), "utf8");
const cliReadme = readFileSync(resolve(root, "apps/reviewer-cli/README.md"), "utf8");

assert.match(rootReadme, /--strict.*exits with code `2`/);
assert.match(cliReadme, /--strict.*exit with status code `2`/);

const { runCli } = await import(
  pathToFileURL(resolve(root, "apps/reviewer-cli/src/cli.ts")).href
);

const dir = mkdtempSync(join(tmpdir(), "grant-proof-strict-"));
try {
  const packetPath = join(dir, "packet.json");
  writeFileSync(
    packetPath,
    JSON.stringify({
      foundationId: "fnd_northstar",
      cycleId: "cyc_spring",
      cycleName: "Spring 2026",
      deadlineDate: "2026-06-30",
      applications: [
        {
          id: "app_1",
          foundationId: "fnd_northstar",
          cycleId: "cyc_spring",
          organizationId: "org_harbor",
          organizationName: "Harbor Arts",
          applicantEin: "12-3456789",
          title: "Youth Printmaking",
          programArea: "arts",
          requestedAmountCents: 2_000_000,
          submittedAt: "2026-03-10T12:00:00Z",
          status: "under_review",
        },
      ],
      assignments: [{ applicationId: "app_1", reviewerId: "rev_1" }],
      conflicts: [{ reviewerId: "rev_1", ein: "123456789", reason: "Board member" }],
      scores: [],
    }),
  );

  const res = await runCli(["check-conflicts", packetPath, "--strict"]);
  assert.match(res.stdout, /Conflicts found for cycle cyc_spring: 1/);
  assert.equal(
    res.exitCode,
    0,
    "Expected cli.ts to erroneously return exitCode 0 despite --strict and detected conflict",
  );
} finally {
  rmSync(dir, { recursive: true, force: true });
}
