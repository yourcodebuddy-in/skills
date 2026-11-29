import { formatDay, isValidDay, startOfWeek, validateEntry } from "@quarterhour/timecalc";
import { requireMember } from "../auth.ts";
import { HttpError, positiveInt, readJson, sendJson } from "../http.ts";
import type { Context, Router } from "../router.ts";
import { createEntry, deleteEntry, type EntryFilters, getEntry, isLocked, listWeek, updateEntry } from "../store/entries.ts";
import { getProject } from "../store/projects.ts";
import { timesheetStatus } from "../store/timesheets.ts";

const assertActiveProject = (ctx: Context, workspaceId: number, projectId: number): void => {
  const project = getProject(ctx.db, workspaceId, projectId);
  if (!project || project.archived) {
    throw new HttpError(422, "projectId is not an active project in this workspace");
  }
};

const assertWeekOpen = (ctx: Context, workspaceId: number, userId: number, date: string): void => {
  const weekStart = startOfWeek(date);
  if (isLocked(timesheetStatus(ctx.db, workspaceId, userId, weekStart))) {
    throw new HttpError(409, `the timesheet for the week of ${weekStart} has already been submitted`);
  }
};

const MAX_SEARCH_LENGTH = 100;

const readFilters = (params: URLSearchParams): EntryFilters => {
  const filters: EntryFilters = {};
  if (params.has("project")) {
    filters.projectId = positiveInt(params.get("project"), "project");
  }
  const search = params.get("q")?.trim() ?? "";
  if (search.length > MAX_SEARCH_LENGTH) {
    throw new HttpError(400, `q must be at most ${MAX_SEARCH_LENGTH} characters`);
  }
  if (search !== "") {
    filters.search = search;
  }
  return filters;
};

const listForWeek = (ctx: Context): void => {
  const workspaceId = positiveInt(ctx.params.workspace, "workspace");
  const member = requireMember(ctx, workspaceId);
  const day = ctx.url.searchParams.get("week") ?? formatDay(new Date());
  if (!isValidDay(day)) {
    throw new HttpError(400, "week must be a day in YYYY-MM-DD form");
  }
  const weekStart = startOfWeek(day);
  sendJson(ctx.res, 200, {
    weekStart,
    status: timesheetStatus(ctx.db, workspaceId, member.userId, weekStart),
    entries: listWeek(ctx.db, workspaceId, member.userId, weekStart, readFilters(ctx.url.searchParams)),
  });
};

const create = async (ctx: Context): Promise<void> => {
  const workspaceId = positiveInt(ctx.params.workspace, "workspace");
  const member = requireMember(ctx, workspaceId);
  const result = validateEntry(await readJson(ctx.req));
  if (!result.ok) {
    throw new HttpError(400, "some fields are invalid", { issues: result.issues });
  }
  assertActiveProject(ctx, workspaceId, result.value.projectId);
  assertWeekOpen(ctx, workspaceId, member.userId, result.value.date);
  sendJson(ctx.res, 201, createEntry(ctx.db, workspaceId, member.userId, result.value));
};

const update = async (ctx: Context): Promise<void> => {
  const workspaceId = positiveInt(ctx.params.workspace, "workspace");
  const member = requireMember(ctx, workspaceId);
  const entry = getEntry(ctx.db, workspaceId, positiveInt(ctx.params.id, "id"));
  if (!entry) {
    throw new HttpError(404, "entry not found");
  }
  if (entry.userId !== member.userId && member.role !== "manager") {
    throw new HttpError(403, "you can only change your own entries");
  }
  const changes = (await readJson(ctx.req)) as Record<string, unknown>;
  const result = validateEntry({ ...entry, ...changes });
  if (!result.ok) {
    throw new HttpError(400, "some fields are invalid", { issues: result.issues });
  }
  assertActiveProject(ctx, entry.workspaceId, result.value.projectId);
  assertWeekOpen(ctx, entry.workspaceId, entry.userId, entry.date);
  assertWeekOpen(ctx, entry.workspaceId, entry.userId, result.value.date);
  updateEntry(ctx.db, entry.id, result.value);
  sendJson(ctx.res, 200, { ...entry, ...result.value, weekStart: startOfWeek(result.value.date) });
};

const remove = (ctx: Context): void => {
  const workspaceId = positiveInt(ctx.params.workspace, "workspace");
  const member = requireMember(ctx, workspaceId);
  const entry = getEntry(ctx.db, workspaceId, positiveInt(ctx.params.id, "id"));
  if (!entry) {
    throw new HttpError(404, "entry not found");
  }
  if (entry.userId !== member.userId && member.role !== "manager") {
    throw new HttpError(403, "you can only delete your own entries");
  }
  assertWeekOpen(ctx, entry.workspaceId, entry.userId, entry.date);
  deleteEntry(ctx.db, entry.id);
  ctx.res.writeHead(204).end();
};

export const registerEntryRoutes = (router: Router): void => {
  router.add("GET", "/api/workspaces/:workspace/entries", listForWeek);
  router.add("POST", "/api/workspaces/:workspace/entries", create);
  router.add("PATCH", "/api/workspaces/:workspace/entries/:id", update);
  router.add("DELETE", "/api/workspaces/:workspace/entries/:id", remove);
};
