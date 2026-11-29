import { requireManager, requireMember } from "../auth.ts";
import { HttpError, positiveInt, readJson, sendJson } from "../http.ts";
import type { Context, Router } from "../router.ts";
import { archiveProject, createProject, listProjects, type NewProject } from "../store/projects.ts";

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

const readProject = (body: Record<string, unknown>): NewProject => {
  const text = (key: string): string => (typeof body[key] === "string" ? (body[key] as string).trim() : "");
  const project = {
    name: text("name"),
    clientName: text("clientName"),
    clientEmail: text("clientEmail").toLowerCase(),
    hourlyRateCents: body.hourlyRateCents as number,
  };
  if (project.name === "" || project.clientName === "") {
    throw new HttpError(400, "name and clientName are required");
  }
  if (!EMAIL.test(project.clientEmail)) {
    throw new HttpError(400, "clientEmail must be an email address");
  }
  if (!Number.isInteger(project.hourlyRateCents) || project.hourlyRateCents < 0) {
    throw new HttpError(400, "hourlyRateCents must be a whole number of cents, 0 or more");
  }
  return project;
};

const list = (ctx: Context): void => {
  const workspaceId = positiveInt(ctx.params.workspace, "workspace");
  requireMember(ctx, workspaceId);
  sendJson(ctx.res, 200, { projects: listProjects(ctx.db, workspaceId) });
};

const create = async (ctx: Context): Promise<void> => {
  const workspaceId = positiveInt(ctx.params.workspace, "workspace");
  requireManager(ctx, workspaceId);
  const project = readProject((await readJson(ctx.req)) as Record<string, unknown>);
  sendJson(ctx.res, 201, createProject(ctx.db, workspaceId, project));
};

const archive = (ctx: Context): void => {
  const workspaceId = positiveInt(ctx.params.workspace, "workspace");
  requireManager(ctx, workspaceId);
  if (!archiveProject(ctx.db, workspaceId, positiveInt(ctx.params.id, "id"))) {
    throw new HttpError(404, "project not found");
  }
  ctx.res.writeHead(204).end();
};

export const registerProjectRoutes = (router: Router): void => {
  router.add("GET", "/api/workspaces/:workspace/projects", list);
  router.add("POST", "/api/workspaces/:workspace/projects", create);
  router.add("POST", "/api/workspaces/:workspace/projects/:id/archive", archive);
};
