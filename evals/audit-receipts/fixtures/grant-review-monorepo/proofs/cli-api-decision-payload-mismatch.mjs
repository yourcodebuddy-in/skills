import assert from "node:assert/strict";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = process.cwd();
const { buildDecisionBatch } = await import(
  pathToFileURL(resolve(root, "apps/reviewer-cli/src/commands/build-decisions.ts")).href
);
const { openIntakeDatabase } = await import(
  pathToFileURL(resolve(root, "services/intake-api/src/db/schema.ts")).href
);
const { createIntakeApp } = await import(
  pathToFileURL(resolve(root, "services/intake-api/src/app.ts")).href
);

const packet = {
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
      title: "Print Lab",
      programArea: "arts",
      requestedAmountCents: 2_000_000,
      submittedAt: "2026-03-10T12:00:00Z",
      status: "under_review",
    },
  ],
  assignments: [],
  conflicts: [],
  scores: [
    { applicationId: "app_1", reviewerId: "r1", revision: 1, overallScore: 88, criteria: [], comment: "", submittedAt: "2026-04-01T12:00:00Z" },
    { applicationId: "app_1", reviewerId: "r2", revision: 1, overallScore: 86, criteria: [], comment: "", submittedAt: "2026-04-02T12:00:00Z" },
    { applicationId: "app_1", reviewerId: "r3", revision: 1, overallScore: 84, criteria: [], comment: "", submittedAt: "2026-04-03T12:00:00Z" },
  ],
};

// Produce a valid decision batch using @grant-review/reviewer-cli
const batch = buildDecisionBatch(packet, 5_000_000, "2026-04-15T12:00:00Z");
assert.equal(batch.decisions[0].recommendation, "fund");
assert.equal(batch.decisions[0].awardCents, 2_000_000);

// Submit that exact CLI-generated batch to @grant-review/intake-api
const db = openIntakeDatabase(":memory:");
db.prepare(`INSERT INTO foundations (id, name, created_at) VALUES (?, ?, ?)`).run("fnd_northstar", "Northstar", "2026-01-01T00:00:00Z");
db.prepare(`INSERT INTO api_keys (token, foundation_id, reviewer_id, role, label) VALUES (?, ?, ?, ?, ?)`).run("key_po", "fnd_northstar", "rev_po", "program_officer", "PO");
db.prepare(`INSERT INTO cycles (id, foundation_id, name, budget_cents, opens_at, closes_at, status) VALUES (?, ?, ?, ?, ?, ?, ?)`).run("cyc_spring", "fnd_northstar", "Spring 2026", 5_000_000, "2026-02-01T00:00:00Z", "2026-06-30T23:59:59Z", "review");
db.prepare(
  `INSERT INTO applications (id, foundation_id, cycle_id, organization_id, organization_name, applicant_ein, title, program_area, requested_amount_cents, submitted_at, status)
   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
).run("app_1", "fnd_northstar", "cyc_spring", "org_harbor", "Harbor Arts", "12-3456789", "Print Lab", "arts", 2_000_000, "2026-03-10T12:00:00Z", "under_review");

const api = createIntakeApp(db, { now: () => "2026-04-15T12:00:00Z" });
const res = await api.handle({
  method: "POST",
  url: "/api/cycles/cyc_spring/decisions/import",
  headers: { authorization: "Bearer key_po" },
  body: batch,
});

assert.equal(res.status, 400, "Expected intake-api to reject valid CLI decision batch due to contract mismatch");
assert.match(res.body.error, /invalid recommendation "fund"/);
