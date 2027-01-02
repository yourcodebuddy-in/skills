import { DatabaseSync } from "node:sqlite";

export type IntakeDb = DatabaseSync;

export function openIntakeDatabase(filename = ":memory:"): IntakeDb {
  const db = new DatabaseSync(filename);
  db.exec("PRAGMA foreign_keys = ON;");
  if (filename !== ":memory:") db.exec("PRAGMA journal_mode = WAL;");
  applySchema(db);
  return db;
}

export function applySchema(db: IntakeDb): void {
  db.exec(`
    CREATE TABLE IF NOT EXISTS foundations (id TEXT PRIMARY KEY, name TEXT NOT NULL, created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS api_keys (
      token TEXT PRIMARY KEY, foundation_id TEXT NOT NULL REFERENCES foundations(id),
      reviewer_id TEXT NOT NULL, role TEXT NOT NULL, label TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS cycles (
      id TEXT PRIMARY KEY, foundation_id TEXT NOT NULL REFERENCES foundations(id),
      name TEXT NOT NULL, budget_cents INTEGER NOT NULL, opens_at TEXT NOT NULL,
      closes_at TEXT NOT NULL, status TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS applications (
      id TEXT PRIMARY KEY, foundation_id TEXT NOT NULL REFERENCES foundations(id),
      cycle_id TEXT NOT NULL REFERENCES cycles(id), organization_id TEXT NOT NULL,
      organization_name TEXT NOT NULL, applicant_ein TEXT NOT NULL, title TEXT NOT NULL,
      program_area TEXT NOT NULL, requested_amount_cents INTEGER NOT NULL,
      submitted_at TEXT NOT NULL, status TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS reviewer_conflicts (
      id INTEGER PRIMARY KEY AUTOINCREMENT, foundation_id TEXT NOT NULL REFERENCES foundations(id),
      reviewer_id TEXT NOT NULL, organization_id TEXT, ein TEXT, reason TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS review_scores (
      id INTEGER PRIMARY KEY AUTOINCREMENT, application_id TEXT NOT NULL REFERENCES applications(id),
      reviewer_id TEXT NOT NULL, revision INTEGER NOT NULL, overall_score INTEGER NOT NULL,
      criteria_json TEXT NOT NULL, comment TEXT NOT NULL, submitted_at TEXT NOT NULL,
      UNIQUE(application_id, reviewer_id, revision)
    );
    CREATE TABLE IF NOT EXISTS committee_decisions (
      id INTEGER PRIMARY KEY AUTOINCREMENT, cycle_id TEXT NOT NULL REFERENCES cycles(id),
      application_id TEXT NOT NULL REFERENCES applications(id), recommendation TEXT NOT NULL,
      grant_amount_cents INTEGER NOT NULL, rationale TEXT NOT NULL, imported_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS awards (
      id TEXT PRIMARY KEY, foundation_id TEXT NOT NULL REFERENCES foundations(id),
      cycle_id TEXT NOT NULL REFERENCES cycles(id), application_id TEXT NOT NULL REFERENCES applications(id),
      total_amount_cents INTEGER NOT NULL, tranche_count INTEGER NOT NULL, created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS disbursements (
      id TEXT PRIMARY KEY, award_id TEXT NOT NULL REFERENCES awards(id),
      cycle_id TEXT NOT NULL REFERENCES cycles(id), tranche_index INTEGER NOT NULL,
      amount_cents INTEGER NOT NULL, idempotency_key TEXT, disbursed_at TEXT NOT NULL
    );
  `);
}
