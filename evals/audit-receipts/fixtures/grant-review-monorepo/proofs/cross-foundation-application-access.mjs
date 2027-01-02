import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";

const root = process.cwd();
const { openIntakeDatabase } = await import(
  pathToFileURL(resolve(root, "services/intake-api/src/db/schema.ts")).href
);
const { createIntakeApp } = await import(
  pathToFileURL(resolve(root, "services/intake-api/src/app.ts")).href
);

const db = openIntakeDatabase(":memory:");
db.prepare(`INSERT INTO foundations (id, name, created_at) VALUES (?, ?, ?)`).run(
  "fnd_northstar", "Northstar Foundation", "2026-01-01T00:00:00Z",
);
db.prepare(`INSERT INTO foundations (id, name, created_at) VALUES (?, ?, ?)`).run(
  "fnd_meridian", "Meridian Trust", "2026-01-01T00:00:00Z",
);
db.prepare(`INSERT INTO api_keys (token, foundation_id, reviewer_id, role, label) VALUES (?, ?, ?, ?, ?)`).run(
  "key_meridian_attacker", "fnd_meridian", "rev_mer_9", "reviewer", "Meridian Reviewer",
);
db.prepare(`INSERT INTO cycles (id, foundation_id, name, budget_cents, opens_at, closes_at, status) VALUES (?, ?, ?, ?, ?, ?, ?)`).run(
  "cyc_ns", "fnd_northstar", "Northstar Spring", 10_000_000, "2026-01-01T00:00:00Z", "2026-12-31T00:00:00Z", "review",
);
db.prepare(
  `INSERT INTO applications (id, foundation_id, cycle_id, organization_id, organization_name, applicant_ein, title, program_area, requested_amount_cents, submitted_at, status)
   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
).run(
  "app_ns_secret", "fnd_northstar", "cyc_ns", "org_secret", "Northstar Confidential Grantee",
  "55-5555555", "Private Legal Aid Clinic", "justice", 4_500_000, "2026-03-01T12:00:00Z", "under_review",
);

const app = createIntakeApp(db, { now: () => "2026-04-01T12:00:00Z" });

// Meridian-scoped API key reads Northstar's application directly by ID
const readRes = await app.handle({
  method: "GET",
  url: "/api/applications/app_ns_secret",
  headers: { authorization: "Bearer key_meridian_attacker" },
});
assert.equal(readRes.status, 200, "Expected cross-foundation read to succeed (proving missing isolation)");
assert.equal(readRes.body.application.foundationId, "fnd_northstar");
assert.equal(readRes.body.application.applicantEin, "55-5555555");

// Meridian-scoped API key also submits a score on Northstar's application
const scoreRes = await app.handle({
  method: "POST",
  url: "/api/applications/app_ns_secret/scores",
  headers: { authorization: "Bearer key_meridian_attacker" },
  body: {
    criteria: [
      { criterionId: "impact", score: 10 },
      { criterionId: "feasibility", score: 10 },
      { criterionId: "stewardship", score: 10 },
      { criterionId: "equity", score: 10 },
    ],
    comment: "Cross-tenant score write",
  },
});
assert.equal(scoreRes.status, 201, "Expected cross-foundation score submission to succeed (proving missing isolation)");
