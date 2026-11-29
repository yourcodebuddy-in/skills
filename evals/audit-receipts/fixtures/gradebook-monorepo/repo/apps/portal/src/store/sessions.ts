import { hashToken, newToken, SESSION_TTL_MS } from "../auth.ts";
import type { Db } from "../db.ts";

/** Starts a session and returns its token. Only the token's hash is stored. */
export const createSession = (db: Db, userId: number, now: Date): string => {
  const token = newToken();
  const expiresAt = new Date(now.getTime() + SESSION_TTL_MS).toISOString();
  db.prepare("INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)").run(hashToken(token), userId, expiresAt);
  return token;
};

/** The user id of a session that hasn't expired. */
export const findSessionUser = (db: Db, token: string, now: Date): number | null => {
  const row = db.prepare("SELECT user_id FROM sessions WHERE token_hash = ? AND expires_at > ?").get(hashToken(token), now.toISOString()) as
    | { user_id: number }
    | undefined;
  return row?.user_id ?? null;
};

export const deleteSession = (db: Db, token: string): void => {
  db.prepare("DELETE FROM sessions WHERE token_hash = ?").run(hashToken(token));
};
