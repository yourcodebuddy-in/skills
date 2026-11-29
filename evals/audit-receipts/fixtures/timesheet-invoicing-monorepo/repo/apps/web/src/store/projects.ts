import type { DatabaseSync } from "node:sqlite";
import { now } from "../db.ts";

export interface Project {
  id: number;
  workspaceId: number;
  name: string;
  clientName: string;
  clientEmail: string;
  hourlyRateCents: number;
  archived: boolean;
}

export interface NewProject {
  name: string;
  clientName: string;
  clientEmail: string;
  hourlyRateCents: number;
}

const toProject = (row: Record<string, unknown>): Project => ({
  id: Number(row.id),
  workspaceId: Number(row.workspace_id),
  name: String(row.name),
  clientName: String(row.client_name),
  clientEmail: String(row.client_email),
  hourlyRateCents: Number(row.hourly_rate_cents),
  archived: row.archived === 1,
});

export const createProject = (db: DatabaseSync, workspaceId: number, project: NewProject): Project => {
  const result = db
    .prepare(
      `INSERT INTO projects (workspace_id, name, client_name, client_email, hourly_rate_cents, created_at)
       VALUES (?, ?, ?, ?, ?, ?)`,
    )
    .run(workspaceId, project.name, project.clientName, project.clientEmail, project.hourlyRateCents, now());
  return { id: Number(result.lastInsertRowid), workspaceId, ...project, archived: false };
};

export const listProjects = (db: DatabaseSync, workspaceId: number): Project[] =>
  db
    .prepare("SELECT * FROM projects WHERE workspace_id = ? ORDER BY archived, name")
    .all(workspaceId)
    .map((row) => toProject(row as Record<string, unknown>));

export const getProject = (db: DatabaseSync, workspaceId: number, id: number): Project | null => {
  const row = db.prepare("SELECT * FROM projects WHERE workspace_id = ? AND id = ?").get(workspaceId, id);
  return row ? toProject(row as Record<string, unknown>) : null;
};

export const archiveProject = (db: DatabaseSync, workspaceId: number, id: number): boolean =>
  db.prepare("UPDATE projects SET archived = 1 WHERE workspace_id = ? AND id = ?").run(workspaceId, id).changes > 0;
