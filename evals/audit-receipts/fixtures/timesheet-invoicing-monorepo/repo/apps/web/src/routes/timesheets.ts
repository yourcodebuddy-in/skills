import { isValidDay, startOfWeek } from "@quarterhour/timecalc";
import { requireManager, requireMember } from "../auth.ts";
import { HttpError, positiveInt, sendJson } from "../http.ts";
import { notifyWorkspace, type WorkspaceEvent } from "../notify.ts";
import type { Context, Router } from "../router.ts";
import { approveTimesheet, getTimesheet, listTimesheets, submitTimesheet, type Timesheet } from "../store/timesheets.ts";

const notify = async (ctx: Context, type: WorkspaceEvent["type"], timesheet: Timesheet): Promise<void> => {
  try {
    await notifyWorkspace(ctx.config.notifyWebhookUrl, {
      type,
      workspaceId: timesheet.workspaceId,
      timesheetId: timesheet.id,
      userEmail: timesheet.userEmail,
      weekStart: timesheet.weekStart,
    });
  } catch (error) {
    ctx.log.warn("webhook delivery failed", { type, timesheetId: timesheet.id, error: String(error) });
  }
};

const submit = async (ctx: Context): Promise<void> => {
  const workspaceId = positiveInt(ctx.params.workspace, "workspace");
  const member = requireMember(ctx, workspaceId);
  const week = ctx.params.week ?? "";
  if (!isValidDay(week) || startOfWeek(week) !== week) {
    throw new HttpError(400, "week must be the Monday that starts the week, in YYYY-MM-DD form");
  }
  const result = submitTimesheet(ctx.db, workspaceId, member.userId, week);
  if (!result.ok) {
    throw result.reason === "empty"
      ? new HttpError(422, "there are no entries in that week to submit")
      : new HttpError(409, "that week has already been submitted");
  }
  await notify(ctx, "timesheet.submitted", result.timesheet);
  sendJson(ctx.res, 201, result.timesheet);
};

const list = (ctx: Context): void => {
  const workspaceId = positiveInt(ctx.params.workspace, "workspace");
  requireManager(ctx, workspaceId);
  const status = ctx.url.searchParams.get("status") ?? "submitted";
  if (status !== "submitted" && status !== "approved") {
    throw new HttpError(400, 'status must be "submitted" or "approved"');
  }
  sendJson(ctx.res, 200, { timesheets: listTimesheets(ctx.db, workspaceId, status) });
};

const approve = async (ctx: Context): Promise<void> => {
  const workspaceId = positiveInt(ctx.params.workspace, "workspace");
  const manager = requireManager(ctx, workspaceId);
  const id = positiveInt(ctx.params.id, "id");
  const approved = approveTimesheet(ctx.db, workspaceId, id, manager.userId);
  const timesheet = getTimesheet(ctx.db, workspaceId, id);
  if (!timesheet) {
    throw new HttpError(404, "timesheet not found");
  }
  if (!approved) {
    throw new HttpError(409, `the timesheet is already ${timesheet.status}`);
  }
  await notify(ctx, "timesheet.approved", timesheet);
  sendJson(ctx.res, 200, timesheet);
};

export const registerTimesheetRoutes = (router: Router): void => {
  router.add("GET", "/api/workspaces/:workspace/timesheets", list);
  router.add("POST", "/api/workspaces/:workspace/timesheets/:week/submit", submit);
  router.add("POST", "/api/workspaces/:workspace/timesheets/:id/approve", approve);
};
