import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = process.cwd();
const readme = readFileSync(resolve(root, "README.md"), "utf8");
assert.match(readme, /normalized applicant tax-ID \(EIN\) matches.*HTTP `409`/);

const { openIntakeDatabase } = await import(
  pathToFileURL(resolve(root, "services/intake-api/src/db/schema.ts")).href
);
const { createIntakeApp } = await import(
  pathToFileURL(resolve(root, "services/intake-api/src/app.ts")).href
);
const { getAllScoreRevisionsForApplication } = await import(
  pathToFileURL(resolve(root, "services/intake-api/src/store/score-store.ts")).href
);

const db = openIntakeDatabase(":memory:");
db.prepare(`INSERT INTO foundations (id, name, created_at) VALUES (?, ?, ?)`).run("fnd_1", "Northstar", "2026-01-01T00:00:00Z");
db.prepare(`INSERT INTO api_keys (token, foundation_id, reviewer_id, role, label) VALUES (?, ?, ?, ?, ?)`).run("key_rev", "fnd_1", "rev_conflict", "reviewer", "Conflicted Reviewer");
db.prepare(`INSERT INTO cycles (id, foundation_id, name, budget_cents, opens_at, closes_at, status) VALUES (?, ?, ?, ?, ?, ?, ?)`).run("cyc_1", "fnd_1", "Spring 2026", 10_000_000, "2026-01-01T00:00:00Z", "2026-12-31T00:00:00Z", "review");
db.prepare(
  `INSERT INTO applications (id, foundation_id, cycle_id, organization_id, organization_name, applicant_ein, title, program_area, requested_amount_cents, submitted_at, status)
   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
).run("app_1", "fnd_1", "cyc_1", "org_a", "Harbor Arts", "123456789", "Studio Grants", "arts", 1_000_000, "2026-03-01T12:00:00Z", "under_review");
db.prepare(
  `INSERT INTO reviewer_conflicts (foundation_id, reviewer_id, organization_id, ein, reason) VALUES (?, ?, ?, ?, ?)`,
).run("fnd_1", "rev_conflict", null, "12-3456789", "Board treasurer");

const app = createIntakeApp(db, { now: () => "2026-04-01T12:00:00Z" });
const res = await app.handle({
  method: "POST",
  url: "/api/applications/app_1/scores",
  headers: { authorization: "Bearer key_rev" },
  body: {
    criteria: [
      { criterionId: "impact", score: 90 },
      { criterionId: "feasibility", score: 90 },
      { criterionId: "stewardship", score: 90 },
      { criterionId: "equity", score: 90 },
    ],
    comment: "Should be blocked",
  },
});

assert.equal(res.status, 409, "Expected normalized EIN conflict to reject with HTTP 409");
assert.equal(getAllScoreRevisionsForApplication(db, "app_1").length, 0, "Expected zero scores persisted");
