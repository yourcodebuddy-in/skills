import { DatabaseSync } from "node:sqlite";

export const MAX_ATTEMPTS = 5;

export interface Job {
  id: number;
  workspaceId: number;
  period: string;
  attempts: number;
}

const SCHEMA = `
CREATE TABLE IF NOT EXISTS jobs (
  id INTEGER PRIMARY KEY,
  workspace_id INTEGER NOT NULL,
  period TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'running', 'done', 'failed')),
  attempts INTEGER NOT NULL DEFAULT 0,
  not_before TEXT NOT NULL,
  invoices INTEGER,
  last_error TEXT,
  updated_at TEXT NOT NULL,
  UNIQUE (workspace_id, period)
);

CREATE TABLE IF NOT EXISTS invoiced_clients (
  job_id INTEGER NOT NULL REFERENCES jobs (id),
  client_email TEXT NOT NULL,
  invoice_number TEXT NOT NULL,
  created_at TEXT NOT NULL,
  PRIMARY KEY (job_id, client_email)
);
`;

export const openJobs = (path: string): DatabaseSync => {
  const db = new DatabaseSync(path);
  db.exec("PRAGMA busy_timeout = 5000");
  db.exec(SCHEMA);
  return db;
};

/** Adds a job for a workspace and period, unless there already is one. */
export const enqueue = (db: DatabaseSync, workspaceId: number, period: string, now: Date): boolean => {
  const stamp = now.toISOString();
  return (
    db
      .prepare("INSERT INTO jobs (workspace_id, period, not_before, updated_at) VALUES (?, ?, ?, ?) ON CONFLICT DO NOTHING")
      .run(workspaceId, period, stamp, stamp).changes > 0
  );
};

/** Takes the oldest job that is due and marks it running. */
export const claimNext = (db: DatabaseSync, now: Date): Job | null => {
  const row = db
    .prepare(
      `UPDATE jobs SET status = 'running', attempts = attempts + 1, updated_at = ?
       WHERE id = (SELECT id FROM jobs WHERE status = 'pending' AND not_before <= ? ORDER BY id LIMIT 1)
       RETURNING id, workspace_id, period, attempts`,
    )
    .get(now.toISOString(), now.toISOString());
  if (!row) {
    return null;
  }
  return { id: Number(row.id), workspaceId: Number(row.workspace_id), period: String(row.period), attempts: Number(row.attempts) };
};

export const markDone = (db: DatabaseSync, id: number, invoices: number, now: Date): void => {
  db.prepare("UPDATE jobs SET status = 'done', invoices = ?, last_error = NULL, updated_at = ? WHERE id = ?").run(invoices, now.toISOString(), id);
};

/** Puts a job back to wait for a later poll, or gives up after MAX_ATTEMPTS. */
export const markFailed = (db: DatabaseSync, id: number, error: string, retryAt: Date, now: Date): void => {
  db.prepare(
    `UPDATE jobs SET status = CASE WHEN attempts >= ? THEN 'failed' ELSE 'pending' END,
       last_error = ?, not_before = ?, updated_at = ?
     WHERE id = ?`,
  ).run(MAX_ATTEMPTS, error, retryAt.toISOString(), now.toISOString(), id);
};

/** After a restart, jobs left running by the old process start again. */
export const requeueRunning = (db: DatabaseSync, now: Date): number =>
  Number(db.prepare("UPDATE jobs SET status = 'pending', updated_at = ? WHERE status = 'running'").run(now.toISOString()).changes);

export const jobStatus = (db: DatabaseSync, id: number): { status: string; attempts: number; lastError: string | null } | null => {
  const row = db.prepare("SELECT status, attempts, last_error FROM jobs WHERE id = ?").get(id);
  if (!row) {
    return null;
  }
  return { status: String(row.status), attempts: Number(row.attempts), lastError: row.last_error === null ? null : String(row.last_error) };
};

/** Clients a job has already invoiced and emailed, so a retry can skip them. */
export const invoicedClients = (db: DatabaseSync, jobId: number): Set<string> =>
  new Set(db.prepare("SELECT client_email FROM invoiced_clients WHERE job_id = ?").all(jobId).map((row) => String(row.client_email)));

export const recordInvoiced = (db: DatabaseSync, jobId: number, clientEmail: string, invoiceNumber: string, now: Date): void => {
  db.prepare("INSERT INTO invoiced_clients (job_id, client_email, invoice_number, created_at) VALUES (?, ?, ?, ?)").run(
    jobId,
    clientEmail,
    invoiceNumber,
    now.toISOString(),
  );
};
