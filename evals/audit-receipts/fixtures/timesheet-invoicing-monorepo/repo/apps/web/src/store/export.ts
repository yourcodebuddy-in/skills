import type { DatabaseSync } from "node:sqlite";
import type { ApprovedEntry, ExportPage } from "@quarterhour/timecalc";

/** Approved, billable-or-not entries of a workspace with `from <= date < to`, oldest id first. */
export const listApproved = (
  db: DatabaseSync,
  workspaceId: number,
  range: { from: string; to: string },
  offset: number,
  limit: number,
): ExportPage => {
  const rows = db
    .prepare(
      `SELECT entries.id, entries.workspace_id, users.email AS user_email, entries.project_id,
              projects.name AS project_name, projects.client_name, projects.client_email,
              entries.date, entries.minutes, entries.billable, projects.hourly_rate_cents
       FROM entries
       JOIN timesheets ON timesheets.workspace_id = entries.workspace_id AND timesheets.user_id = entries.user_id
                      AND timesheets.week_start = entries.week_start AND timesheets.status = 'approved'
       JOIN projects ON projects.id = entries.project_id
       JOIN users ON users.id = entries.user_id
       WHERE entries.workspace_id = ? AND entries.date >= ? AND entries.date < ? AND entries.deleted_at IS NULL
       ORDER BY entries.id
       LIMIT ? OFFSET ?`,
    )
    .all(workspaceId, range.from, range.to, limit + 1, offset) as Record<string, unknown>[];

  const entries: ApprovedEntry[] = rows.slice(0, limit).map((row) => ({
    id: Number(row.id),
    workspaceId: Number(row.workspace_id),
    userEmail: String(row.user_email),
    projectId: Number(row.project_id),
    projectName: String(row.project_name),
    clientName: String(row.client_name),
    clientEmail: String(row.client_email),
    date: String(row.date),
    minutes: Number(row.minutes),
    billable: row.billable === 1,
    hourlyRateCents: Number(row.hourly_rate_cents),
  }));
  return { entries, nextOffset: rows.length > limit ? offset + limit : null };
};
