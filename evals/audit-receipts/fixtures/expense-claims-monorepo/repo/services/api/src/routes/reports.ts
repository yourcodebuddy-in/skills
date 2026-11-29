import { isIsoDate, monthBounds } from "@outlay/policy";
import { type Handler, HttpError, json, type Route, requireRole } from "../http.ts";
import { buildExportRows, EXPORT_FORMATS, type Exporter } from "../services/exports.ts";
import { categoryTotals } from "../store/reports.ts";

const monthly: Handler = (ctx, req) => {
  requireRole(req.user, "manager", "finance");
  const month = req.query.get("month") ?? ctx.now().toISOString().slice(0, 7);
  let bounds: { from: string; to: string };
  try {
    bounds = monthBounds(month);
  } catch {
    throw new HttpError(400, "bad_month", `"${month}" is not a month; use YYYY-MM`);
  }
  const categories = categoryTotals(ctx.db, req.user.companyId, bounds.from, bounds.to);
  const totalMinor = categories.reduce((sum, row) => sum + row.totalMinor, 0);
  return json(200, { month, ...bounds, categories, totalMinor });
};

const exportClaims: Handler = async (ctx, req) => {
  requireRole(req.user, "finance");
  const from = req.query.get("from");
  const to = req.query.get("to");
  if (!(isIsoDate(from) && isIsoDate(to)) || from > to) {
    throw new HttpError(400, "bad_range", "Give ?from=YYYY-MM-DD&to=YYYY-MM-DD with from on or before to");
  }
  const format = req.query.get("format") ?? "csv";
  if (!(EXPORT_FORMATS as readonly string[]).includes(format)) {
    throw new HttpError(400, "bad_format", `format must be one of ${EXPORT_FORMATS.join(", ")}`);
  }
  const exporter = (await import(`../exporters/${format}.ts`)) as Exporter;
  const rows = buildExportRows(ctx.db, req.user.companyId, from, to);
  return {
    status: 200,
    headers: {
      "content-type": exporter.contentType,
      "content-disposition": `attachment; filename="claims-${from}-to-${to}.${format}"`,
    },
    body: exporter.render(rows),
  };
};

export const reportRoutes: Route[] = [
  { method: "GET", path: "/reports/monthly", handler: monthly },
  { method: "GET", path: "/exports/claims", handler: exportClaims },
];
