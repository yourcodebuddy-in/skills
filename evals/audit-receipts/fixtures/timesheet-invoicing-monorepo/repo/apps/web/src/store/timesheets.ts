import type { DatabaseSync } from "node:sqlite";
import { now } from "../db.ts";
import { listWeek } from "./entries.ts";

export type TimesheetStatus = "open" | "submitted" | "approved";

export interface Timesheet {
  id: number;
  workspaceId: number;
  userId: number;
  userEmail: string;
  weekStart: string;
  status: Exclude<TimesheetStatus, "open">;
  submittedAt: string;
  approvedAt: string | null;
  totalMinutes: number;
}

const SELECT_TIMESHEET = `
  SELECT timesheets.*, users.email AS user_email,
    (SELECT COALESCE(SUM(minutes), 0) FROM entries
     WHERE entries.workspace_id = timesheets.workspace_id AND entries.user_id = timesheets.user_id
       AND entries.week_start = timesheets.week_start AND entries.deleted_at IS NULL) AS total_minutes
  FROM timesheets JOIN users ON users.id = timesheets.user_id`;

const toTimesheet = (row: Record<string, unknown>): Timesheet => ({
  id: Number(row.id),
  workspaceId: Number(row.workspace_id),
  userId: Number(row.user_id),
  userEmail: String(row.user_email),
  weekStart: String(row.week_start),
  status: row.status as Timesheet["status"],
  submittedAt: String(row.submitted_at),
  approvedAt: row.approved_at === null ? null : String(row.approved_at),
  totalMinutes: Number(row.total_minutes),
});

export const timesheetStatus = (db: DatabaseSync, workspaceId: number, userId: number, weekStart: string): TimesheetStatus => {
  const row = db
    .prepare("SELECT status FROM timesheets WHERE workspace_id = ? AND user_id = ? AND week_start = ?")
    .get(workspaceId, userId, weekStart);
  return row ? (row.status as TimesheetStatus) : "open";
};

export type SubmitResult = { ok: true; timesheet: Timesheet } | { ok: false; reason: "empty" | "already-submitted" };

export const submitTimesheet = (db: DatabaseSync, workspaceId: number, userId: number, weekStart: string): SubmitResult => {
  if (listWeek(db, workspaceId, userId, weekStart).length === 0) {
    return { ok: false, reason: "empty" };
  }
  const result = db
    .prepare(
      `INSERT INTO timesheets (workspace_id, user_id, week_start, status, submitted_at)
       VALUES (?, ?, ?, 'submitted', ?) ON CONFLICT (workspace_id, user_id, week_start) DO NOTHING`,
    )
    .run(workspaceId, userId, weekStart, now());
  if (result.changes === 0) {
    return { ok: false, reason: "already-submitted" };
  }
  const timesheet = getTimesheet(db, workspaceId, Number(result.lastInsertRowid));
  if (!timesheet) {
    throw new Error("timesheet missing right after insert");
  }
  return { ok: true, timesheet };
};

export const getTimesheet = (db: DatabaseSync, workspaceId: number, id: number): Timesheet | null => {
  const row = db.prepare(`${SELECT_TIMESHEET} WHERE timesheets.workspace_id = ? AND timesheets.id = ?`).get(workspaceId, id);
  return row ? toTimesheet(row as Record<string, unknown>) : null;
};

export const listTimesheets = (db: DatabaseSync, workspaceId: number, status: Timesheet["status"]): Timesheet[] =>
  db
    .prepare(`${SELECT_TIMESHEET} WHERE timesheets.workspace_id = ? AND timesheets.status = ? ORDER BY week_start, user_email`)
    .all(workspaceId, status)
    .map((row) => toTimesheet(row as Record<string, unknown>));

export const approveTimesheet = (db: DatabaseSync, workspaceId: number, id: number, managerId: number): boolean =>
  db
    .prepare(
      `UPDATE timesheets SET status = 'approved', approved_at = ?, approved_by = ?
       WHERE workspace_id = ? AND id = ? AND status = 'submitted'`,
    )
    .run(now(), managerId, workspaceId, id).changes > 0;
