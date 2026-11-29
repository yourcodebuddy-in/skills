import { randomBytes, scryptSync, timingSafeEqual } from "node:crypto";
import type { IncomingMessage, ServerResponse } from "node:http";

import { parseCookies, readForm, redirect, sendHtml } from "./http.ts";
import type { Store } from "./store/index.ts";
import { signInPage } from "./views/sign-in.ts";

export type Staff = {
  id: number;
  libraryId: number;
  branchId: number;
  name: string;
};

const COOKIE = "desk_session";
const KEY_LENGTH = 32;

export const hashPassword = (password: string): string => {
  const salt = randomBytes(16).toString("hex");
  return `${salt}:${scryptSync(password, salt, KEY_LENGTH).toString("hex")}`;
};

export const verifyPassword = (password: string, stored: string): boolean => {
  const [salt, hash] = stored.split(":");
  if (!(salt && hash)) {
    return false;
  }
  const expected = Buffer.from(hash, "hex");
  const actual = scryptSync(password, salt, KEY_LENGTH);
  return expected.length === actual.length && timingSafeEqual(expected, actual);
};

export const currentStaff = (req: IncomingMessage, store: Store, now: Date): Staff | null => {
  const token = parseCookies(req.headers.cookie).get(COOKIE);
  return token ? store.staff.bySession(token, now.toISOString()) : null;
};

export const handleSignIn = async (
  req: IncomingMessage,
  res: ServerResponse,
  store: Store,
  now: Date,
  sessionHours: number,
): Promise<void> => {
  const form = await readForm(req);
  const account = store.staff.byNumber(form.get("staffNumber")?.trim() ?? "");
  if (!(account && verifyPassword(form.get("password") ?? "", account.passwordHash))) {
    sendHtml(res, 401, signInPage("That staff number and password don't match."));
    return;
  }
  const token = randomBytes(32).toString("base64url");
  const expiresAt = new Date(now.getTime() + sessionHours * 3_600_000).toISOString();
  store.staff.createSession(token, account.id, expiresAt);
  redirect(res, "/checkout", {
    "set-cookie": `${COOKIE}=${token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=${sessionHours * 3600}`,
  });
};

export const handleSignOut = (req: IncomingMessage, res: ServerResponse, store: Store): void => {
  const token = parseCookies(req.headers.cookie).get(COOKIE);
  if (token) {
    store.staff.deleteSession(token);
  }
  redirect(res, "/sign-in", { "set-cookie": `${COOKIE}=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0` });
};
