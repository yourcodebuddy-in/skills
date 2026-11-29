import type { Config } from "./config.ts";
import { HttpError, parseCookies } from "./http.ts";
import type { Context } from "./router.ts";
import { findSessionUser } from "./store/sessions.ts";
import type { User } from "./store/users.ts";
import { findMembership, type Membership } from "./store/workspaces.ts";

export const SESSION_COOKIE = "qh_session";

const DAY_SECONDS = 86_400;

export const sessionToken = (ctx: Context): string | null => parseCookies(ctx.req.headers.cookie).get(SESSION_COOKIE) ?? null;

export const currentUser = (ctx: Context): User => {
  const token = sessionToken(ctx);
  const user = token ? findSessionUser(ctx.db, token) : null;
  if (!user) {
    throw new HttpError(401, "sign in first");
  }
  return user;
};

/** The signed-in user's membership of a workspace. Someone outside it gets a 404, as if it didn't exist. */
export const requireMember = (ctx: Context, workspaceId: number): Membership & { email: string } => {
  const user = currentUser(ctx);
  const membership = findMembership(ctx.db, workspaceId, user.id);
  if (!membership) {
    throw new HttpError(404, "workspace not found");
  }
  return { ...membership, email: user.email };
};

export const requireManager = (ctx: Context, workspaceId: number): Membership & { email: string } => {
  const member = requireMember(ctx, workspaceId);
  if (member.role !== "manager") {
    throw new HttpError(403, "only a workspace manager can do this");
  }
  return member;
};

export const sessionCookie = (token: string, config: Config): string => {
  const parts = [`${SESSION_COOKIE}=${token}`, "Path=/", "HttpOnly", "SameSite=Strict", `Max-Age=${config.sessionDays * DAY_SECONDS}`];
  if (config.secureCookies) {
    parts.push("Secure");
  }
  return parts.join("; ");
};

export const clearedSessionCookie = (): string => `${SESSION_COOKIE}=; Path=/; HttpOnly; SameSite=Strict; Max-Age=0`;
