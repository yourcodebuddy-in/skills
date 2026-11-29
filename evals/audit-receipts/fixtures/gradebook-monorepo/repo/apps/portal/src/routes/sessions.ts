import { bearerToken, requireUser, verifyPassword } from "../auth.ts";
import type { Handler } from "../context.ts";
import { HttpError, readJson, send } from "../http.ts";
import { createSession, deleteSession } from "../store/sessions.ts";
import { findUserByEmail, passwordHashFor } from "../store/users.ts";

export const signIn: Handler = async ({ db, req, res, now }) => {
  const body = await readJson(req);
  const email = typeof body.email === "string" ? body.email : "";
  const password = typeof body.password === "string" ? body.password : "";
  const user = findUserByEmail(db, email);
  const stored = user ? passwordHashFor(db, user.id) : null;
  if (!user || !stored || !verifyPassword(password, stored)) {
    throw new HttpError(401, "The email or password is wrong");
  }
  const token = createSession(db, user.id, now());
  send(res, 201, { token, user: { id: user.id, name: user.name, role: user.role } });
};

export const signOut: Handler = async ({ db, req, res, now }) => {
  requireUser(db, req, now());
  deleteSession(db, bearerToken(req)!);
  send(res, 200, { ok: true });
};
