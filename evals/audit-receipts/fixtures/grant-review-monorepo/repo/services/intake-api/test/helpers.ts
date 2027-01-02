import { createIntakeApp } from "../src/app.ts";
import { openIntakeDatabase } from "../src/db/schema.ts";

export function createSeededIntake(nowIso = "2026-04-01T12:00:00Z") {
  const db = openIntakeDatabase(":memory:");
  db.prepare(`INSERT INTO foundations (id, name, created_at) VALUES (?, ?, ?)`).run("fnd_northstar", "Northstar Foundation", "2026-01-01T00:00:00Z");
  db.prepare(`INSERT INTO foundations (id, name, created_at) VALUES (?, ?, ?)`).run("fnd_meridian", "Meridian Trust", "2026-01-01T00:00:00Z");
  db.prepare(`INSERT INTO api_keys (token, foundation_id, reviewer_id, role, label) VALUES (?, ?, ?, ?, ?)`).run("key_ns_po", "fnd_northstar", "rev_po", "program_officer", "Northstar PO");
  db.prepare(`INSERT INTO api_keys (token, foundation_id, reviewer_id, role, label) VALUES (?, ?, ?, ?, ?)`).run("key_rev1", "fnd_northstar", "rev_1", "reviewer", "Reviewer One");
  db.prepare(`INSERT INTO api_keys (token, foundation_id, reviewer_id, role, label) VALUES (?, ?, ?, ?, ?)`).run("key_rev2", "fnd_northstar", "rev_2", "reviewer", "Reviewer Two");
  db.prepare(`INSERT INTO api_keys (token, foundation_id, reviewer_id, role, label) VALUES (?, ?, ?, ?, ?)`).run("key_mer_po", "fnd_meridian", "rev_mer_1", "program_officer", "Meridian PO");
  db.prepare(`INSERT INTO cycles (id, foundation_id, name, budget_cents, opens_at, closes_at, status) VALUES (?, ?, ?, ?, ?, ?, ?)`).run(
    "cyc_spring", "fnd_northstar", "Northstar Spring 2026", 5_000_000, "2026-02-01T00:00:00Z", "2026-06-30T23:59:59Z", "open",
  );
  db.prepare(
    `INSERT INTO applications (id, foundation_id, cycle_id, organization_id, organization_name, applicant_ein, title, program_area, requested_amount_cents, submitted_at, status)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
  ).run("app_1", "fnd_northstar", "cyc_spring", "org_harbor", "Harbor Arts", "123456789", "Studio Grants", "arts", 2_000_000, "2026-03-10T12:00:00Z", "under_review");
  db.prepare(`INSERT INTO reviewer_conflicts (foundation_id, reviewer_id, organization_id, ein, reason) VALUES (?, ?, ?, ?, ?)`).run(
    "fnd_northstar", "rev_2", null, "12-3456789", "Former board secretary",
  );

  const app = createIntakeApp(db, { now: () => nowIso });
  return { db, app };
}
