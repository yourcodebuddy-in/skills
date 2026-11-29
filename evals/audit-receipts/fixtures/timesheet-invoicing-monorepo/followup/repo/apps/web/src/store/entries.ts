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

export interface EntryFilters {
  projectId?: number;
  search?: string;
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

export const getEntry = (db: DatabaseSync, workspaceId: number, id: number): Entry | null => {
  const row = db.prepare("SELECT * FROM entries WHERE workspace_id = ? AND id = ? AND deleted_at IS NULL").get(workspaceId, id);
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

const likePattern = (text: string): string => `%${text.replaceAll("\\", "\\\\").replaceAll("%", "\\%").replaceAll("_", "\\_")}%`;

export const listWeek = (
  db: DatabaseSync,
  workspaceId: number,
  userId: number,
  weekStart: string,
  filters: EntryFilters = {},
): WeekEntry[] => {
  const conditions = ["entries.workspace_id = ?", "entries.user_id = ?", "entries.week_start = ?", "entries.deleted_at IS NULL"];
  const params: Array<number | string> = [workspaceId, userId, weekStart];
  if (filters.projectId !== undefined) {
    conditions.push("entries.project_id = ?");
    params.push(filters.projectId);
  }
  if (filters.search) {
    conditions.push(`entries.description LIKE '${likePattern(filters.search)}' ESCAPE '\\'`);
  }
  return db
    .prepare(
      `SELECT entries.*, projects.name AS project_name, projects.hourly_rate_cents
       FROM entries JOIN projects ON projects.id = entries.project_id
       WHERE ${conditions.join(" AND ")}
       ORDER BY entries.date, entries.id`,
    )
    .all(...params)
    .map((row) => {
      const record = row as Record<string, unknown>;
      return { ...toEntry(record), projectName: String(record.project_name), hourlyRateCents: Number(record.hourly_rate_cents) };
    });
};
