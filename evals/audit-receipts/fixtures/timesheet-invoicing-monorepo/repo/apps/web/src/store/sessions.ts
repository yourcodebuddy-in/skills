import { createHash, randomBytes } from "node:crypto";
import type { DatabaseSync } from "node:sqlite";
import type { User } from "./users.ts";

const DAY_MS = 86_400_000;

const hashToken = (token: string): string => createHash("sha256").update(token).digest("hex");

export const createSession = (db: DatabaseSync, userId: number, days: number): string => {
  const token = randomBytes(32).toString("base64url");
  const expiresAt = new Date(Date.now() + days * DAY_MS).toISOString();
  db.prepare("INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)").run(hashToken(token), userId, expiresAt);
  return token;
};

export const findSessionUser = (db: DatabaseSync, token: string): User | null => {
  const row = db
    .prepare(
      `SELECT users.id, users.email FROM sessions
       JOIN users ON users.id = sessions.user_id
       WHERE sessions.token_hash = ? AND sessions.expires_at > ?`,
    )
    .get(hashToken(token), new Date().toISOString());
  return row ? { id: Number(row.id), email: String(row.email) } : null;
};

export const deleteSession = (db: DatabaseSync, token: string): void => {
  db.prepare("DELETE FROM sessions WHERE token_hash = ?").run(hashToken(token));
};
