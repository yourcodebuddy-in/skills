import { isIsoDate, isSupportedCurrency, type RateTable } from "@outlay/policy";
import { type Handler, HttpError, json, type Route, readJson, requireRole } from "../http.ts";
import { getCompany, latestRates, saveRates } from "../store/companies.ts";

const parseRates = (body: unknown, base: string): RateTable => {
  const rates = (body as { rates?: unknown } | null)?.rates;
  if (typeof rates !== "object" || rates === null || Array.isArray(rates)) {
    throw new HttpError(400, "bad_rates", 'Send { "rates": { "USD": 1.08, ... } }');
  }
  for (const [code, value] of Object.entries(rates)) {
    if (!isSupportedCurrency(code) || code === base) {
      throw new HttpError(400, "bad_rates", `${code} is not a supported currency other than ${base}`);
    }
    if (typeof value !== "number" || !Number.isFinite(value) || value <= 0) {
      throw new HttpError(400, "bad_rates", `The rate for ${code} must be a positive number`);
    }
  }
  return { base, rates: rates as Record<string, number> };
};

const putRates: Handler = (ctx, req) => {
  requireRole(req.user, "finance");
  const day = req.params.day ?? "";
  if (!isIsoDate(day)) {
    throw new HttpError(400, "bad_day", "Use a YYYY-MM-DD date in the path");
  }
  const company = getCompany(ctx.db, req.user.companyId);
  const table = parseRates(readJson(req), company.currency);
  saveRates(ctx.db, company.id, day, table);
  return json(200, { day, ...table });
};

const policy: Handler = (ctx, req) => {
  const company = getCompany(ctx.db, req.user.companyId);
  return json(200, { policy: company.policy, rates: latestRates(ctx.db, company.id) ?? null });
};

export const adminRoutes: Route[] = [
  { method: "PUT", path: "/rates/:day", handler: putRates },
  { method: "GET", path: "/policy", handler: policy },
];
