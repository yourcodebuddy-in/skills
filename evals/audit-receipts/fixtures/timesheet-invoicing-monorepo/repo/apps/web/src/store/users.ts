import { randomBytes, scryptSync, timingSafeEqual } from "node:crypto";
import type { DatabaseSync } from "node:sqlite";
import { now } from "../db.ts";

const KEY_LENGTH = 32;

export interface User {
  id: number;
  email: string;
}

const hashPassword = (password: string): string => {
  const salt = randomBytes(16);
  const key = scryptSync(password, salt, KEY_LENGTH);
  return `scrypt$${salt.toString("base64")}$${key.toString("base64")}`;
};

const passwordMatches = (password: string, stored: string): boolean => {
  const [, salt, key] = stored.split("$");
  if (!salt || !key) {
    return false;
  }
  const expected = Buffer.from(key, "base64");
  const actual = scryptSync(password, Buffer.from(salt, "base64"), expected.length);
  return timingSafeEqual(actual, expected);
};

export const createUser = (db: DatabaseSync, email: string, password: string): User | null => {
  const result = db
    .prepare("INSERT INTO users (email, password_hash, created_at) VALUES (?, ?, ?) ON CONFLICT (email) DO NOTHING")
    .run(email, hashPassword(password), now());
  if (result.changes === 0) {
    return null;
  }
  return { id: Number(result.lastInsertRowid), email };
};

export const findUserByEmail = (db: DatabaseSync, email: string): User | null => {
  const row = db.prepare("SELECT id, email FROM users WHERE email = ?").get(email);
  return row ? { id: Number(row.id), email: String(row.email) } : null;
};

export const checkPassword = (db: DatabaseSync, email: string, password: string): User | null => {
  const row = db.prepare("SELECT id, email, password_hash FROM users WHERE email = ?").get(email);
  if (!row || !passwordMatches(password, String(row.password_hash))) {
    return null;
  }
  return { id: Number(row.id), email: String(row.email) };
};
