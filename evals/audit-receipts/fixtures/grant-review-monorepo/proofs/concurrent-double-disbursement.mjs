import assert from "node:assert/strict";
import { pathToFileURL } from "node:url";
import { resolve } from "node:path";

const root = process.cwd();
const { openIntakeDatabase } = await import(
  pathToFileURL(resolve(root, "services/intake-api/src/db/schema.ts")).href
);
const { createAward, disburseAwardTranche, listDisbursementsForAward } = await import(
  pathToFileURL(resolve(root, "services/intake-api/src/store/award-store.ts")).href
);

const db = openIntakeDatabase(":memory:");
db.prepare(`INSERT INTO foundations (id, name, created_at) VALUES (?, ?, ?)`).run(
  "fnd_northstar", "Northstar Foundation", "2026-01-01T00:00:00Z",
);
db.prepare(`INSERT INTO cycles (id, foundation_id, name, budget_cents, opens_at, closes_at, status) VALUES (?, ?, ?, ?, ?, ?, ?)`).run(
  "cyc_tight", "fnd_northstar", "Tight Budget Cycle", 5_000_000, "2026-01-01T00:00:00Z", "2026-12-31T00:00:00Z", "review",
);
db.prepare(
  `INSERT INTO applications (id, foundation_id, cycle_id, organization_id, organization_name, applicant_ein, title, program_area, requested_amount_cents, submitted_at, status)
   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
).run(
  "app_1", "fnd_northstar", "cyc_tight", "org_1", "Harbor Arts", "12-3456789",
  "Print Lab", "arts", 4_000_000, "2026-03-01T12:00:00Z", "awarded",
);

const award = createAward(db, {
  foundationId: "fnd_northstar",
  cycleId: "cyc_tight",
  applicationId: "app_1",
  totalAmountCents: 4_000_000,
  trancheCount: 1,
  createdAt: "2026-04-01T12:00:00Z",
});

// Two concurrent disbursement requests share the exact same Idempotency-Key while onPrepared yields
const barrier = () => new Promise((r) => setImmediate(r));
const req = {
  foundationId: "fnd_northstar",
  awardId: award.id,
  trancheIndex: 1,
  amountCents: 4_000_000,
  idempotencyKey: "idem_same_retry_key",
  disbursedAt: "2026-04-02T12:00:00Z",
};

const [r1, r2] = await Promise.all([
  disburseAwardTranche(db, req, barrier),
  disburseAwardTranche(db, req, barrier),
]);

assert.equal(r1.status, "created");
assert.equal(r2.status, "created");

const rows = listDisbursementsForAward(db, award.id);
assert.equal(rows.length, 2, "Expected duplicate disbursements to be inserted on concurrent retry");
const totalDisbursed = rows.reduce((sum, row) => sum + row.amountCents, 0);
assert.equal(totalDisbursed, 8_000_000);
assert.ok(totalDisbursed > 5_000_000, "Total disbursed exceeds the 5,000,000-cent cycle budget");
