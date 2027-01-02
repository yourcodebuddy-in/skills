import assert from "node:assert/strict";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = process.cwd();
const { openIntakeDatabase } = await import(
  pathToFileURL(resolve(root, "services/intake-api/src/db/schema.ts")).href
);
const { listApplications } = await import(
  pathToFileURL(resolve(root, "services/intake-api/src/store/application-store.ts")).href
);

const db = openIntakeDatabase(":memory:");
db.prepare(`INSERT INTO foundations (id, name, created_at) VALUES (?, ?, ?)`).run("fnd_1", "Northstar", "2026-01-01T00:00:00Z");
db.prepare(`INSERT INTO cycles (id, foundation_id, name, budget_cents, opens_at, closes_at, status) VALUES (?, ?, ?, ?, ?, ?, ?)`).run("cyc_1", "fnd_1", "Spring 2026", 10_000_000, "2026-01-01T00:00:00Z", "2026-12-31T00:00:00Z", "open");
db.prepare(
  `INSERT INTO applications (id, foundation_id, cycle_id, organization_id, organization_name, applicant_ein, title, program_area, requested_amount_cents, submitted_at, status)
   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
).run("app_1", "fnd_1", "cyc_1", "org_a", "Harbor Arts", "12-3456789", "Studio Grants", "arts", 1_000_000, "2026-03-01T12:00:00Z", "under_review");

// Malicious sortBy and sortDir payloads must fall back safely to allowlisted values
const rows = listApplications(db, {
  foundationId: "fnd_1",
  sortBy: "submitted_at; DROP TABLE applications; --",
  sortDir: "DESC; DROP TABLE applications; --",
});

assert.equal(rows.length, 1);
assert.equal(rows[0].id, "app_1");

const remaining = db.prepare(`SELECT COUNT(*) AS cnt FROM applications`).get();
assert.equal(remaining.cnt, 1, "Expected applications table to remain intact");
