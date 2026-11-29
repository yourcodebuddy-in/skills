import type { DatabaseSync } from "node:sqlite";
import type { EntryInput } from "@quarterhour/timecalc";
import { startOfWeek } from "@quarterhour/timecalc";
import { now } from "../db.ts";
import type { TimesheetStatus } from "./timesheets.ts";

export interface Entry {
  id: number;
  workspaceId: number;
  userId: number;
  projectId: number;
  date: string;
  weekStart: string;
  minutes: number;
  description: string;
  billable: boolean;
}

export interface WeekEntry extends Entry {
  projectName: string;
  hourlyRateCents: number;
}

const toEntry = (row: Record<string, unknown>): Entry => ({
  id: Number(row.id),
  workspaceId: Number(row.workspace_id),
  userId: Number(row.user_id),
  projectId: Number(row.project_id),
  date: String(row.date),
  weekStart: String(row.week_start),
  minutes: Number(row.minutes),
  description: String(row.description),
  billable: row.billable === 1,
});

/** Entries can change only while their week's timesheet is open. */
export const isLocked = (status: TimesheetStatus): boolean => status !== "open";

export const createEntry = (db: DatabaseSync, workspaceId: number, userId: number, input: EntryInput): Entry => {
  const stamp = now();
  const weekStart = startOfWeek(input.date);
  const result = db
    .prepare(
      `INSERT INTO entries (workspace_id, user_id, project_id, date, week_start, minutes, description, billable, created_at, updated_at)
       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
    )
    .run(workspaceId, userId, input.projectId, input.date, weekStart, input.minutes, input.description, input.billable ? 1 : 0, stamp, stamp);
  return { id: Number(result.lastInsertRowid), workspaceId, userId, weekStart, ...input };
};

export const getEntry = (db: DatabaseSync, id: number): Entry | null => {
  const row = db.prepare("SELECT * FROM entries WHERE id = ? AND deleted_at IS NULL").get(id);
  return row ? toEntry(row as Record<string, unknown>) : null;
};

export const updateEntry = (db: DatabaseSync, id: number, input: EntryInput): void => {
  db.prepare(
    `UPDATE entries SET project_id = ?, date = ?, week_start = ?, minutes = ?, description = ?, billable = ?, updated_at = ?
     WHERE id = ?`,
  ).run(input.projectId, input.date, startOfWeek(input.date), input.minutes, input.description, input.billable ? 1 : 0, now(), id);
};

export const deleteEntry = (db: DatabaseSync, id: number): void => {
  db.prepare("DELETE FROM entries WHERE id = ?").run(id);
};

export const listWeek = (db: DatabaseSync, workspaceId: number, userId: number, weekStart: string): WeekEntry[] =>
  db
    .prepare(
      `SELECT entries.*, projects.name AS project_name, projects.hourly_rate_cents
       FROM entries JOIN projects ON projects.id = entries.project_id
       WHERE entries.workspace_id = ? AND entries.user_id = ? AND entries.week_start = ? AND entries.deleted_at IS NULL
       ORDER BY entries.date, entries.id`,
    )
    .all(workspaceId, userId, weekStart)
    .map((row) => {
      const record = row as Record<string, unknown>;
      return { ...toEntry(record), projectName: String(record.project_name), hourlyRateCents: Number(record.hourly_rate_cents) };
    });
