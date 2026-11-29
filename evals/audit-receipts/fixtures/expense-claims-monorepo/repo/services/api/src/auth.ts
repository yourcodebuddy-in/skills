import { createHash } from "node:crypto";
import type { Db } from "./db.ts";
import { HttpError } from "./http.ts";
import { getUserByTokenHash, type User } from "./store/users.ts";

const BEARER = /^Bearer\s+(\S+)$/i;

export const hashToken = (token: string): string => createHash("sha256").update(token).digest("hex");

export const authenticate = (db: Db, header: string | undefined): User => {
  const token = header ? BEARER.exec(header)?.[1] : undefined;
  const user = token ? getUserByTokenHash(db, hashToken(token)) : undefined;
  if (!user) {
    throw new HttpError(401, "unauthorized", "Send a valid API token as 'Authorization: Bearer <token>'");
  }
  return user;
};
