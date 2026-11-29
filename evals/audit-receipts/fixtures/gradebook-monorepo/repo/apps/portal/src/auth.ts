import { createHash, randomBytes, scryptSync, timingSafeEqual } from "node:crypto";
import type { IncomingMessage } from "node:http";
import type { Db } from "./db.ts";
import { HttpError } from "./http.ts";
import { findSessionUser } from "./store/sessions.ts";
import { getUser, type User } from "./store/users.ts";

export const SESSION_TTL_MS = 12 * 60 * 60 * 1000;
const KEY_LENGTH = 32;

export const newToken = (): string => randomBytes(32).toString("base64url");

export const hashToken = (token: string): string => createHash("sha256").update(token).digest("hex");

export const hashPassword = (password: string): string => {
  const salt = randomBytes(16);
  return `${salt.toString("hex")}:${scryptSync(password, salt, KEY_LENGTH).toString("hex")}`;
};

export const verifyPassword = (password: string, stored: string): boolean => {
  const [salt, key] = stored.split(":");
  if (!salt || !key) {
    return false;
  }
  const actual = scryptSync(password, Buffer.from(salt, "hex"), KEY_LENGTH);
  const expected = Buffer.from(key, "hex");
  return expected.length === actual.length && timingSafeEqual(actual, expected);
};

export const bearerToken = (req: IncomingMessage): string | null => {
  const header = req.headers.authorization ?? "";
  return header.startsWith("Bearer ") ? header.slice("Bearer ".length) : null;
};

/** The signed-in user, or a 401. */
export const requireUser = (db: Db, req: IncomingMessage, now: Date): User => {
  const token = bearerToken(req);
  const userId = token ? findSessionUser(db, token, now) : null;
  const user = userId === null ? null : getUser(db, userId);
  if (!user) {
    throw new HttpError(401, "Sign in first");
  }
  return user;
};

/** Compares a presented service token with the configured one. */
export const tokenMatches = (presented: string | null, expected: string): boolean => {
  if (!presented) {
    return false;
  }
  const a = Buffer.from(hashToken(presented));
  const b = Buffer.from(hashToken(expected));
  return timingSafeEqual(a, b);
};
