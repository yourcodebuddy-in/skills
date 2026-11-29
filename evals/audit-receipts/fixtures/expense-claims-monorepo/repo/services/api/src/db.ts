import { DatabaseSync } from "node:sqlite";

export type Db = DatabaseSync;

const MIGRATIONS: readonly string[] = [
  `CREATE TABLE companies (
     id INTEGER PRIMARY KEY,
     name TEXT NOT NULL,
     currency TEXT NOT NULL DEFAULT 'EUR',
     time_zone TEXT NOT NULL DEFAULT 'UTC',
     policy_json TEXT NOT NULL DEFAULT '{}'
   );
   CREATE TABLE users (
     id INTEGER PRIMARY KEY,
     company_id INTEGER NOT NULL REFERENCES companies(id),
     email TEXT NOT NULL UNIQUE,
     name TEXT NOT NULL,
     role TEXT NOT NULL CHECK (role IN ('employee', 'manager', 'finance')),
     token_hash TEXT NOT NULL UNIQUE,
     iban TEXT
   );
   CREATE TABLE claims (
     id INTEGER PRIMARY KEY,
     company_id INTEGER NOT NULL REFERENCES companies(id),
     employee_id INTEGER NOT NULL REFERENCES users(id),
     number TEXT,
     title TEXT NOT NULL,
     status TEXT NOT NULL DEFAULT 'draft',
     currency TEXT NOT NULL,
     total_minor INTEGER NOT NULL DEFAULT 0,
     approvals_required INTEGER NOT NULL DEFAULT 1,
     created_at TEXT NOT NULL,
     submitted_at INTEGER,
     paid_at TEXT,
     deleted_at TEXT
   );
   CREATE INDEX claims_company ON claims (company_id, status);
   CREATE TABLE receipts (
     id INTEGER PRIMARY KEY,
     company_id INTEGER NOT NULL REFERENCES companies(id),
     claim_id INTEGER NOT NULL REFERENCES claims(id),
     sha256 TEXT NOT NULL,
     filename TEXT NOT NULL,
     content_type TEXT NOT NULL,
     size INTEGER NOT NULL,
     created_at TEXT NOT NULL
   );
   CREATE TABLE claim_lines (
     id INTEGER PRIMARY KEY,
     claim_id INTEGER NOT NULL REFERENCES claims(id),
     line_no INTEGER NOT NULL,
     date TEXT NOT NULL,
     category TEXT NOT NULL,
     description TEXT NOT NULL,
     amount_minor INTEGER NOT NULL,
     currency TEXT NOT NULL,
     converted_minor INTEGER,
     rate REAL,
     receipt_id INTEGER REFERENCES receipts(id),
     removed INTEGER NOT NULL DEFAULT 0,
     UNIQUE (claim_id, line_no)
   );
   CREATE TABLE approvals (
     claim_id INTEGER NOT NULL REFERENCES claims(id),
     user_id INTEGER NOT NULL REFERENCES users(id),
     created_at TEXT NOT NULL,
     PRIMARY KEY (claim_id, user_id)
   );
   CREATE TABLE claim_events (
     id INTEGER PRIMARY KEY,
     claim_id INTEGER NOT NULL REFERENCES claims(id),
     actor TEXT NOT NULL,
     kind TEXT NOT NULL,
     detail TEXT NOT NULL DEFAULT '',
     at TEXT NOT NULL
   );
   CREATE TABLE payouts (
     id INTEGER PRIMARY KEY,
     claim_id INTEGER NOT NULL REFERENCES claims(id),
     amount_minor INTEGER NOT NULL,
     currency TEXT NOT NULL,
     bank_reference TEXT NOT NULL,
     created_at TEXT NOT NULL
   );
   CREATE TABLE rates (
     company_id INTEGER NOT NULL REFERENCES companies(id),
     day TEXT NOT NULL,
     table_json TEXT NOT NULL,
     PRIMARY KEY (company_id, day)
   );
   CREATE TABLE notifications (
     id INTEGER PRIMARY KEY,
     user_id INTEGER NOT NULL REFERENCES users(id),
     subject TEXT NOT NULL,
     body TEXT NOT NULL,
     created_at TEXT NOT NULL,
     sent_at TEXT
   );`,
  "CREATE INDEX claim_lines_claim ON claim_lines (claim_id); CREATE INDEX claim_events_claim ON claim_events (claim_id);",
];

export const openDatabase = (path: string): Db => {
  const db = new DatabaseSync(path);
  db.exec("PRAGMA foreign_keys = ON; PRAGMA journal_mode = WAL; PRAGMA busy_timeout = 5000;");
  return db;
};

export const migrate = (db: Db): void => {
  const { user_version: version } = db.prepare("PRAGMA user_version").get() as { user_version: number };
  for (const [index, sql] of MIGRATIONS.entries()) {
    if (index < version) {
      continue;
    }
    transaction(db, () => {
      db.exec(sql);
      db.exec(`PRAGMA user_version = ${index + 1}`);
    });
  }
};

export const transaction = <T>(db: Db, work: () => T): T => {
  db.exec("BEGIN IMMEDIATE");
  try {
    const result = work();
    db.exec("COMMIT");
    return result;
  } catch (error) {
    db.exec("ROLLBACK");
    throw error;
  }
};
