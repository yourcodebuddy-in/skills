import { DatabaseSync } from "node:sqlite";
import { isValidDay } from "@quarterhour/timecalc";
import { requireManager } from "../auth.ts";
import { HttpError, positiveInt, sendJson } from "../http.ts";
import type { Context, Router } from "../router.ts";

interface HoursRow {
  userEmail: string;
  projectName: string;
  minutes: number;
  billableMinutes: number;
}

const hours = (ctx: Context): void => {
  const workspaceId = positiveInt(ctx.params.workspace, "workspace");
  requireManager(ctx, workspaceId);
  const from = ctx.url.searchParams.get("from") ?? "";
  const to = ctx.url.searchParams.get("to") ?? "";
  if (!isValidDay(from) || !isValidDay(to) || to <= from) {
    throw new HttpError(400, "from and to must be days in YYYY-MM-DD form, with from before to");
  }
  const reader = new DatabaseSync(ctx.config.databasePath, { readOnly: true });
  try {
    const rows = reader
      .prepare(
        `SELECT users.email AS user_email, projects.name AS project_name,
                SUM(entries.minutes) AS minutes,
                SUM(CASE WHEN entries.billable = 1 THEN entries.minutes ELSE 0 END) AS billable_minutes
         FROM entries
         JOIN users ON users.id = entries.user_id
         JOIN projects ON projects.id = entries.project_id
         WHERE entries.workspace_id = ? AND entries.date >= ? AND entries.date < ? AND entries.deleted_at IS NULL
         GROUP BY users.email, projects.name
         ORDER BY users.email, projects.name`,
      )
      .all(workspaceId, from, to) as Record<string, unknown>[];
    const report: HoursRow[] = rows.map((row) => ({
      userEmail: String(row.user_email),
      projectName: String(row.project_name),
      minutes: Number(row.minutes),
      billableMinutes: Number(row.billable_minutes),
    }));
    sendJson(ctx.res, 200, { from, to, rows: report });
  } finally {
    reader.close();
  }
};

export const registerReportRoutes = (router: Router): void => {
  router.add("GET", "/api/workspaces/:workspace/reports/hours", hours);
};
