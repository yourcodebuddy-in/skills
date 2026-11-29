import type { DatabaseSync } from "node:sqlite";
import { now } from "../db.ts";

export type Role = "member" | "manager";

export interface Membership {
  workspaceId: number;
  userId: number;
  role: Role;
}

export interface Workspace {
  id: number;
  name: string;
}

export const createWorkspace = (db: DatabaseSync, name: string, ownerId: number): Workspace => {
  db.exec("BEGIN");
  try {
    const result = db.prepare("INSERT INTO workspaces (name, created_at) VALUES (?, ?)").run(name, now());
    const id = Number(result.lastInsertRowid);
    db.prepare("INSERT INTO memberships (workspace_id, user_id, role) VALUES (?, ?, 'manager')").run(id, ownerId);
    db.exec("COMMIT");
    return { id, name };
  } catch (error) {
    db.exec("ROLLBACK");
    throw error;
  }
};

export const getWorkspace = (db: DatabaseSync, id: number): Workspace | null => {
  const row = db.prepare("SELECT id, name FROM workspaces WHERE id = ?").get(id);
  if (!row) {
    return null;
  }
  return { id: Number(row.id), name: String(row.name) };
};

export const findMembership = (db: DatabaseSync, workspaceId: number, userId: number): Membership | null => {
  const row = db
    .prepare("SELECT workspace_id, user_id, role FROM memberships WHERE workspace_id = ? AND user_id = ?")
    .get(workspaceId, userId);
  if (!row) {
    return null;
  }
  return { workspaceId: Number(row.workspace_id), userId: Number(row.user_id), role: row.role as Role };
};

export const addMember = (db: DatabaseSync, workspaceId: number, userId: number, role: Role): void => {
  db.prepare(
    `INSERT INTO memberships (workspace_id, user_id, role) VALUES (?, ?, ?)
     ON CONFLICT (workspace_id, user_id) DO UPDATE SET role = excluded.role`,
  ).run(workspaceId, userId, role);
};
