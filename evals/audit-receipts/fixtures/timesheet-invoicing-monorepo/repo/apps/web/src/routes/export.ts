import { createHash, timingSafeEqual } from "node:crypto";
import { isValidDay } from "@quarterhour/timecalc";
import { HttpError, positiveInt, sendJson } from "../http.ts";
import type { Context, Router } from "../router.ts";
import { listApproved } from "../store/export.ts";

const DEFAULT_LIMIT = 500;
const MAX_LIMIT = 1000;

const digest = (value: string): Buffer => createHash("sha256").update(value).digest();

const assertExportToken = (ctx: Context): void => {
  const given = ctx.req.headers.authorization ?? "";
  if (!timingSafeEqual(digest(given), digest(`Bearer ${ctx.config.exportToken}`))) {
    throw new HttpError(401, "send the export token as a Bearer token");
  }
};

const readOffset = (value: string | null): number => {
  const offset = Number(value ?? 0);
  if (!Number.isInteger(offset) || offset < 0) {
    throw new HttpError(400, "offset must be a whole number, 0 or more");
  }
  return offset;
};

const approved = (ctx: Context): void => {
  assertExportToken(ctx);
  const params = ctx.url.searchParams;
  const workspaceId = positiveInt(params.get("workspace"), "workspace");
  const from = params.get("from") ?? "";
  const to = params.get("to") ?? "";
  if (!isValidDay(from) || !isValidDay(to) || to <= from) {
    throw new HttpError(400, "from and to must be days in YYYY-MM-DD form, with from before to");
  }
  const limit = Math.min(params.has("limit") ? positiveInt(params.get("limit"), "limit") : DEFAULT_LIMIT, MAX_LIMIT);
  sendJson(ctx.res, 200, listApproved(ctx.db, workspaceId, { from, to }, readOffset(params.get("offset")), limit));
};

export const registerExportRoutes = (router: Router): void => {
  router.add("GET", "/api/export/approved", approved);
};
