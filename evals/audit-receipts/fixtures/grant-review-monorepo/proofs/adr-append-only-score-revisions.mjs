import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = process.cwd();
const adr2 = readFileSync(resolve(root, "docs/adr/0002-deterministic-sqlite-and-audit-trail.md"), "utf8");
assert.match(adr2, /Append-only score revisions/);
assert.match(adr2, /UNIQUE.*application_id, reviewer_id, revision/i);

const { openIntakeDatabase } = await import(
  pathToFileURL(resolve(root, "services/intake-api/src/db/schema.ts")).href
);
const {
  appendScoreRevision,
  getAllScoreRevisionsForApplication,
  getLatestScoresForApplication,
} = await import(
  pathToFileURL(resolve(root, "services/intake-api/src/store/score-store.ts")).href
);

const db = openIntakeDatabase(":memory:");
db.prepare(`INSERT INTO foundations (id, name, created_at) VALUES (?, ?, ?)`).run("fnd_1", "Northstar", "2026-01-01T00:00:00Z");
db.prepare(`INSERT INTO cycles (id, foundation_id, name, budget_cents, opens_at, closes_at, status) VALUES (?, ?, ?, ?, ?, ?, ?)`).run("cyc_1", "fnd_1", "Spring 2026", 10_000_000, "2026-01-01T00:00:00Z", "2026-12-31T00:00:00Z", "review");
db.prepare(
  `INSERT INTO applications (id, foundation_id, cycle_id, organization_id, organization_name, applicant_ein, title, program_area, requested_amount_cents, submitted_at, status)
   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
).run("app_1", "fnd_1", "cyc_1", "org_a", "Harbor Arts", "12-3456789", "Studio Grants", "arts", 1_000_000, "2026-03-01T12:00:00Z", "under_review");

const r1 = appendScoreRevision(db, {
  applicationId: "app_1", reviewerId: "rev_1", overallScore: 62, criteria: [], comment: "v1", submittedAt: "2026-04-01T12:00:00Z",
});
const r2 = appendScoreRevision(db, {
  applicationId: "app_1", reviewerId: "rev_1", overallScore: 88, criteria: [], comment: "v2", submittedAt: "2026-04-02T12:00:00Z",
});

assert.equal(r1.revision, 1);
assert.equal(r2.revision, 2);
assert.equal(getAllScoreRevisionsForApplication(db, "app_1").length, 2, "Audit trail keeps both revisions");

const latest = getLatestScoresForApplication(db, "app_1");
assert.equal(latest.length, 1, "Aggregation selects only latest revision per reviewer");
assert.equal(latest[0].overallScore, 88);

// Confirm UNIQUE(application_id, reviewer_id, revision) constraint rejects duplicate revision inserts
assert.throws(() => {
  db.prepare(
    `INSERT INTO review_scores (application_id, reviewer_id, revision, overall_score, criteria_json, comment, submitted_at)
     VALUES (?, ?, ?, ?, ?, ?, ?)`,
  ).run("app_1", "rev_1", 2, 99, "[]", "dup", "2026-04-03T12:00:00Z");
});
