import { evaluateClaim } from "@outlay/policy";
import { type Context, type Handler, HttpError, idParam, json, type Route, type RouteRequest, readJson } from "../http.ts";
import { getCompany, getRates } from "../store/companies.ts";
import {
  type ClaimRow,
  createDraft,
  deleteClaim,
  getClaim,
  getLines,
  getSummary,
  listClaims,
  submitClaim,
  toExpenseLine,
} from "../store/claims.ts";
import { listEvents } from "../store/events.ts";
import { parseClaimPayload } from "../validate.ts";

/** A claim the caller may see: their own, or any in their company for managers and finance. */
export const getVisibleClaim = (ctx: Context, req: RouteRequest): ClaimRow => {
  const claim = getClaim(ctx.db, req.user.companyId, idParam(req, "id"));
  const visible = claim && claim.status !== "deleted" && (req.user.role !== "employee" || claim.employee_id === req.user.id);
  if (!visible) {
    throw new HttpError(404, "not_found", "No such claim");
  }
  return claim;
};

export const getOwnClaim = (ctx: Context, req: RouteRequest, statuses: readonly string[]): ClaimRow => {
  const claim = getVisibleClaim(ctx, req);
  if (claim.employee_id !== req.user.id) {
    throw new HttpError(403, "forbidden", "Only the employee who made a claim can change it");
  }
  if (!statuses.includes(claim.status)) {
    throw new HttpError(409, "wrong_status", `The claim is ${claim.status}`);
  }
  return claim;
};

const create: Handler = (ctx, req) => {
  let payload: ReturnType<typeof parseClaimPayload>;
  try {
    payload = parseClaimPayload(readJson(req));
  } catch {
    throw new HttpError(400, "invalid_input", "Invalid input");
  }
  const company = getCompany(ctx.db, req.user.companyId);
  const id = createDraft(
    ctx.db,
    { companyId: company.id, employeeId: req.user.id, title: payload.title, currency: company.currency, lines: payload.lines },
    ctx.now(),
  );
  const claim = getClaim(ctx.db, company.id, id) as ClaimRow;
  return json(201, { claim: getSummary(ctx.db, claim) });
};

const list: Handler = (ctx, req) => {
  const mine = req.user.role === "employee" || req.query.get("mine") === "true";
  const claims = listClaims(ctx.db, req.user.companyId, {
    employeeId: mine ? req.user.id : undefined,
    status: req.query.get("status") ?? undefined,
    sort: req.query.get("sort") ?? undefined,
  });
  return json(200, { claims });
};

const show: Handler = (ctx, req) => {
  const claim = getVisibleClaim(ctx, req);
  const lines = getLines(ctx.db, claim.id).map((line) => ({
    line: line.line_no,
    ...toExpenseLine(line),
    convertedMinor: line.converted_minor,
    rate: line.rate,
    removed: line.removed === 1,
  }));
  return json(200, { claim: getSummary(ctx.db, claim), lines, history: listEvents(ctx.db, claim.id) });
};

const submit: Handler = (ctx, req) => {
  const claim = getOwnClaim(ctx, req, ["draft", "rejected"]);
  const company = getCompany(ctx.db, req.user.companyId);
  const lines = getLines(ctx.db, claim.id).map(toExpenseLine);
  const evaluation = evaluateClaim(lines, company.policy, {
    now: ctx.now(),
    ratesFor: (day) => getRates(ctx.db, company.id, day),
  });
  if (!evaluation.ok) {
    return json(422, { error: "policy", message: "The claim breaks the expense policy", flags: evaluation.flags });
  }
  submitClaim(ctx.db, claim, evaluation, `user:${req.user.id}`, ctx.now());
  return json(200, { claim: getSummary(ctx.db, claim), evaluation });
};

const remove: Handler = (ctx, req) => {
  const claim = getOwnClaim(ctx, req, ["draft", "rejected"]);
  deleteClaim(ctx.db, claim, `user:${req.user.id}`, ctx.now());
  return { status: 204, headers: {}, body: "" };
};

export const claimRoutes: Route[] = [
  { method: "POST", path: "/claims", handler: create },
  { method: "GET", path: "/claims", handler: list },
  { method: "GET", path: "/claims/:id", handler: show },
  { method: "POST", path: "/claims/:id/submit", handler: submit },
  { method: "DELETE", path: "/claims/:id", handler: remove },
];
