import assert from "node:assert/strict";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = process.cwd();
const { evaluateQuorum } = await import(
  pathToFileURL(resolve(root, "packages/grant-core/src/quorum.ts")).href
);
const { openIntakeDatabase } = await import(
  pathToFileURL(resolve(root, "services/intake-api/src/db/schema.ts")).href
);
const { createIntakeApp } = await import(
  pathToFileURL(resolve(root, "services/intake-api/src/app.ts")).href
);

// Application with only 2 wildly divergent scores (20 and 95 -> spread 75)
const scores = [
  { applicationId: "app_div", reviewerId: "rev_1", revision: 1, overallScore: 20, criteria: [], comment: "", submittedAt: "2026-04-01T12:00:00Z" },
  { applicationId: "app_div", reviewerId: "rev_2", revision: 1, overallScore: 95, criteria: [], comment: "", submittedAt: "2026-04-02T12:00:00Z" },
];

const coreResult = evaluateQuorum("app_div", scores);
assert.equal(coreResult.ready, false, "grant-core rejects 2-review / 75-spread application");

const db = openIntakeDatabase(":memory:");
db.prepare(`INSERT INTO foundations (id, name, created_at) VALUES (?, ?, ?)`).run("fnd_northstar", "Northstar", "2026-01-01T00:00:00Z");
db.prepare(`INSERT INTO api_keys (token, foundation_id, reviewer_id, role, label) VALUES (?, ?, ?, ?, ?)`).run("key_po", "fnd_northstar", "rev_po", "program_officer", "PO");
db.prepare(`INSERT INTO cycles (id, foundation_id, name, budget_cents, opens_at, closes_at, status) VALUES (?, ?, ?, ?, ?, ?, ?)`).run("cyc_1", "fnd_northstar", "Spring 2026", 10_000_000, "2026-01-01T00:00:00Z", "2026-12-31T00:00:00Z", "review");
db.prepare(
  `INSERT INTO applications (id, foundation_id, cycle_id, organization_id, organization_name, applicant_ein, title, program_area, requested_amount_cents, submitted_at, status)
   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
).run("app_div", "fnd_northstar", "cyc_1", "org_1", "Org One", "11-1111111", "Divergent App", "arts", 1_000_000, "2026-03-01T12:00:00Z", "under_review");
for (const s of scores) {
  db.prepare(
    `INSERT INTO review_scores (application_id, reviewer_id, revision, overall_score, criteria_json, comment, submitted_at)
     VALUES (?, ?, ?, ?, ?, ?, ?)`,
  ).run(s.applicationId, s.reviewerId, s.revision, s.overallScore, "[]", "", s.submittedAt);
}

const api = createIntakeApp(db);
const res = await api.handle({
  method: "GET",
  url: "/api/cycles/cyc_1/committee-agenda",
  headers: { authorization: "Bearer key_po" },
});
assert.equal(res.status, 200);
assert.equal(res.body.agenda.length, 1, "intake-api duplicated rule admits 2-review / 75-spread app to committee agenda");
assert.equal(res.body.agenda[0].applicationId, "app_div");
assert.equal(res.body.agenda[0].ready, true);
assert.equal(res.body.agenda[0].spread, 75);
