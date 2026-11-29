import { formatMoney } from "@outlay/policy";
import { type Context, type Handler, HttpError, json, type Route, type RouteRequest, readJson } from "../http.ts";
import { notifyEmployee } from "../services/notifications.ts";
import { addApproval, approvedBy, type ClaimRow, getSummary, rejectClaim, removeLine } from "../store/claims.ts";
import { getVisibleClaim } from "./claims.ts";

const reasonFrom = (body: unknown): string => {
  const reason = (body as { reason?: unknown } | null)?.reason;
  if (typeof reason !== "string" || reason.trim() === "") {
    throw new HttpError(400, "reason_required", "Give a reason in the 'reason' field");
  }
  return reason.trim().slice(0, 500);
};

const loadReviewable = (ctx: Context, req: RouteRequest): ClaimRow => {
  if (req.user.role === "employee") {
    throw new HttpError(403, "forbidden", "Only managers and finance can review claims");
  }
  const claim = getVisibleClaim(ctx, req);
  if (claim.employee_id === req.user.id) {
    throw new HttpError(403, "own_claim", "You can't review your own claim");
  }
  if (claim.status !== "submitted") {
    throw new HttpError(409, "wrong_status", `The claim is ${claim.status}`);
  }
  return claim;
};

const approve: Handler = (ctx, req) => {
  const claim = loadReviewable(ctx, req);
  const approvers = approvedBy(ctx.db, claim.id);
  if (approvers.includes(req.user.id)) {
    throw new HttpError(409, "already_approved", "You've already approved this claim");
  }
  if (approvers.length >= 1 && req.user.role !== "finance") {
    throw new HttpError(403, "finance_required", "The second approval must come from finance");
  }
  const approvals = addApproval(ctx.db, claim, req.user.id, ctx.now());
  if (approvals >= claim.approvals_required) {
    notifyEmployee(ctx.db, claim.id, `${claim.number} approved`, `${formatMoney(claim.total_minor, claim.currency)} will be paid to your account.`, ctx.now());
  }
  return json(200, { claim: getSummary(ctx.db, claim) });
};

const reject: Handler = (ctx, req) => {
  const claim = loadReviewable(ctx, req);
  const reason = reasonFrom(readJson(req));
  rejectClaim(ctx.db, claim);
  notifyEmployee(ctx.db, claim.id, `${claim.number} rejected`, reason, ctx.now());
  return json(200, { claim: getSummary(ctx.db, claim) });
};

const removeOne: Handler = (ctx, req) => {
  const claim = loadReviewable(ctx, req);
  const lineNo = Number(req.params.line);
  const reason = reasonFrom(readJson(req));
  if (!removeLine(ctx.db, claim, lineNo, `user:${req.user.id}`, reason, ctx.now())) {
    throw new HttpError(404, "not_found", "No such line on this claim");
  }
  return json(200, { claim: getSummary(ctx.db, claim) });
};

export const approvalRoutes: Route[] = [
  { method: "POST", path: "/claims/:id/approve", handler: approve },
  { method: "POST", path: "/claims/:id/reject", handler: reject },
  { method: "POST", path: "/claims/:id/lines/:line/remove", handler: removeOne },
];
