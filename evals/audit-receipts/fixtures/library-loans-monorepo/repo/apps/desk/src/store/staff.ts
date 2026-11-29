import type { DatabaseSync } from "node:sqlite";

import type { Staff } from "../auth.ts";

type StaffRow = { id: number; library_id: number; branch_id: number; name: string; password_hash: string };

export const staffStore = (db: DatabaseSync) => ({
  byNumber: (staffNumber: string): { id: number; passwordHash: string } | undefined => {
    const row = db.prepare("SELECT * FROM staff WHERE staff_number = ?").get(staffNumber) as StaffRow | undefined;
    return row ? { id: row.id, passwordHash: row.password_hash } : undefined;
  },

  bySession: (token: string, nowIso: string): Staff | null => {
    const row = db
      .prepare(
        `SELECT staff.* FROM sessions JOIN staff ON staff.id = sessions.staff_id
         WHERE sessions.token = ? AND sessions.expires_at > ?`,
      )
      .get(token, nowIso) as StaffRow | undefined;
    return row ? { id: row.id, libraryId: row.library_id, branchId: row.branch_id, name: row.name } : null;
  },

  createSession: (token: string, staffId: number, expiresAt: string): void => {
    db.prepare("INSERT INTO sessions (token, staff_id, expires_at) VALUES (?, ?, ?)").run(token, staffId, expiresAt);
  },

  deleteSession: (token: string): void => {
    db.prepare("DELETE FROM sessions WHERE token = ?").run(token);
  },
});
