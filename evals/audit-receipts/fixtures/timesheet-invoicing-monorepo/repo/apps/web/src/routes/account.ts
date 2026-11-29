import { clearedSessionCookie, currentUser, requireManager, sessionCookie, sessionToken } from "../auth.ts";
import { HttpError, positiveInt, readJson, sendJson } from "../http.ts";
import type { Context, Router } from "../router.ts";
import { createSession, deleteSession } from "../store/sessions.ts";
import { checkPassword, createUser, findUserByEmail } from "../store/users.ts";
import { addMember, createWorkspace, type Role } from "../store/workspaces.ts";

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const MIN_PASSWORD_LENGTH = 10;
const MAX_NAME_LENGTH = 100;

const readCredentials = async (ctx: Context): Promise<{ email: string; password: string }> => {
  const body = (await readJson(ctx.req)) as Record<string, unknown>;
  const email = typeof body.email === "string" ? body.email.trim().toLowerCase() : "";
  const password = typeof body.password === "string" ? body.password : "";
  if (!EMAIL.test(email)) {
    throw new HttpError(400, "email must be an email address");
  }
  return { email, password };
};

const signUp = async (ctx: Context): Promise<void> => {
  const { email, password } = await readCredentials(ctx);
  if (password.length < MIN_PASSWORD_LENGTH) {
    throw new HttpError(400, `password must be at least ${MIN_PASSWORD_LENGTH} characters`);
  }
  const user = createUser(ctx.db, email, password);
  if (!user) {
    throw new HttpError(409, "an account with that email already exists");
  }
  const token = createSession(ctx.db, user.id, ctx.config.sessionDays);
  ctx.res.setHeader("set-cookie", sessionCookie(token, ctx.config));
  sendJson(ctx.res, 201, user);
};

const signIn = async (ctx: Context): Promise<void> => {
  const { email, password } = await readCredentials(ctx);
  const user = checkPassword(ctx.db, email, password);
  if (!user) {
    throw new HttpError(401, "email or password is wrong");
  }
  const token = createSession(ctx.db, user.id, ctx.config.sessionDays);
  ctx.res.setHeader("set-cookie", sessionCookie(token, ctx.config));
  sendJson(ctx.res, 200, user);
};

const signOut = (ctx: Context): void => {
  const token = sessionToken(ctx);
  if (token) {
    deleteSession(ctx.db, token);
  }
  ctx.res.setHeader("set-cookie", clearedSessionCookie());
  ctx.res.writeHead(204).end();
};

const newWorkspace = async (ctx: Context): Promise<void> => {
  const user = currentUser(ctx);
  const body = (await readJson(ctx.req)) as Record<string, unknown>;
  const name = typeof body.name === "string" ? body.name.trim() : "";
  if (name === "" || name.length > MAX_NAME_LENGTH) {
    throw new HttpError(400, `name must be 1 to ${MAX_NAME_LENGTH} characters`);
  }
  sendJson(ctx.res, 201, createWorkspace(ctx.db, name, user.id));
};

const addWorkspaceMember = async (ctx: Context): Promise<void> => {
  const workspaceId = positiveInt(ctx.params.workspace, "workspace");
  requireManager(ctx, workspaceId);
  const body = (await readJson(ctx.req)) as Record<string, unknown>;
  const role = body.role ?? "member";
  if (role !== "member" && role !== "manager") {
    throw new HttpError(400, 'role must be "member" or "manager"');
  }
  const email = typeof body.email === "string" ? body.email.trim().toLowerCase() : "";
  const user = findUserByEmail(ctx.db, email);
  if (!user) {
    throw new HttpError(404, "no account uses that email; ask them to sign up first");
  }
  addMember(ctx.db, workspaceId, user.id, role as Role);
  sendJson(ctx.res, 200, { userId: user.id, email: user.email, role });
};

export const registerAccountRoutes = (router: Router): void => {
  router.add("POST", "/api/signup", signUp);
  router.add("POST", "/api/login", signIn);
  router.add("POST", "/api/logout", signOut);
  router.add("POST", "/api/workspaces", newWorkspace);
  router.add("POST", "/api/workspaces/:workspace/members", addWorkspaceMember);
};
