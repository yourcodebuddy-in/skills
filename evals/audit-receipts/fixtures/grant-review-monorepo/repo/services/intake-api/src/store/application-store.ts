import type { DatabaseSync } from "node:sqlite";
import type { GrantApplication } from "@grant-review/core";

const SORT_COLUMN_ALLOWLIST = new Map<string, string>([
  ["submitted_at", "submitted_at"],
  ["requested_amount_cents", "requested_amount_cents"],
  ["title", "title"],
  ["organization_name", "organization_name"],
]);

interface ApplicationRow {
  id: string;
  foundation_id: string;
  cycle_id: string;
  organization_id: string;
  organization_name: string;
  applicant_ein: string;
  title: string;
  program_area: string;
  requested_amount_cents: number;
  submitted_at: string;
  status: GrantApplication["status"];
}

function mapRow(row: ApplicationRow): GrantApplication {
  return {
    id: row.id,
    foundationId: row.foundation_id,
    cycleId: row.cycle_id,
    organizationId: row.organization_id,
    organizationName: row.organization_name,
    applicantEin: row.applicant_ein,
    title: row.title,
    programArea: row.program_area,
    requestedAmountCents: row.requested_amount_cents,
    submittedAt: row.submitted_at,
    status: row.status,
  };
}

export interface ListApplicationsQuery {
  foundationId: string;
  cycleId?: string;
  sortBy?: string;
  sortDir?: string;
  limit?: number;
  offset?: number;
}

export function listApplications(db: DatabaseSync, query: ListApplicationsQuery): GrantApplication[] {
  const sortColumn = SORT_COLUMN_ALLOWLIST.get(query.sortBy ?? "") ?? "submitted_at";
  const sortDir = query.sortDir?.toLowerCase() === "asc" ? "ASC" : "DESC";
  const limit = Math.min(Math.max(query.limit ?? 50, 1), 200);
  const offset = Math.max(query.offset ?? 0, 0);

  const sql = `SELECT id, foundation_id, cycle_id, organization_id, organization_name,
      applicant_ein, title, program_area, requested_amount_cents, submitted_at, status
    FROM applications
    WHERE foundation_id = ? ${query.cycleId ? "AND cycle_id = ?" : ""}
    ORDER BY ${sortColumn} ${sortDir}
    LIMIT ? OFFSET ?`;

  const params = query.cycleId
    ? [query.foundationId, query.cycleId, limit, offset]
    : [query.foundationId, limit, offset];
  const rows = db.prepare(sql).all(...params) as unknown as ApplicationRow[];
  return rows.map(mapRow);
}

export function getApplicationById(db: DatabaseSync, applicationId: string): GrantApplication | null {
  const row = db
    .prepare(
      `SELECT id, foundation_id, cycle_id, organization_id, organization_name,
              applicant_ein, title, program_area, requested_amount_cents, submitted_at, status
       FROM applications WHERE id = ?`,
    )
    .get(applicationId) as unknown as ApplicationRow | undefined;
  return row ? mapRow(row) : null;
}

export function insertApplication(db: DatabaseSync, app: GrantApplication): void {
  db.prepare(
    `INSERT INTO applications (id, foundation_id, cycle_id, organization_id, organization_name,
      applicant_ein, title, program_area, requested_amount_cents, submitted_at, status)
     VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
  ).run(
    app.id, app.foundationId, app.cycleId, app.organizationId, app.organizationName,
    app.applicantEin, app.title, app.programArea, app.requestedAmountCents, app.submittedAt, app.status,
  );
}
