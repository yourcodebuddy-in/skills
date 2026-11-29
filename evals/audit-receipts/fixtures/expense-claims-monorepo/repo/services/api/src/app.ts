import { authenticate } from "./auth.ts";
import { type AppRequest, type AppResponse, type Context, HttpError, json, type Route } from "./http.ts";
import { adminRoutes } from "./routes/admin.ts";
import { approvalRoutes } from "./routes/approvals.ts";
import { claimRoutes } from "./routes/claims.ts";
import { receiptRoutes } from "./routes/receipts.ts";
import { reportRoutes } from "./routes/reports.ts";

interface CompiledRoute extends Route {
  pattern: RegExp;
}

const PARAM = /:(\w+)/g;

const compile = (route: Route): CompiledRoute => ({
  ...route,
  pattern: new RegExp(`^${route.path.replace(PARAM, "(?<$1>[^/]+)")}$`),
});

export const createApp = (ctx: Context) => {
  const routes = [...claimRoutes, ...approvalRoutes, ...receiptRoutes, ...reportRoutes, ...adminRoutes].map(compile);

  const handle = async (req: AppRequest): Promise<AppResponse> => {
    const url = new URL(req.url, "http://localhost");
    if (req.method === "GET" && url.pathname === "/health") {
      return json(200, { ok: true });
    }
    const matching = routes.filter((route) => route.pattern.test(url.pathname));
    const route = matching.find((candidate) => candidate.method === req.method);
    try {
      if (!route) {
        throw matching.length > 0
          ? new HttpError(405, "method_not_allowed", `${req.method} is not allowed here`)
          : new HttpError(404, "not_found", "Not found");
      }
      const user = authenticate(ctx.db, req.headers.authorization);
      const params = { ...route.pattern.exec(url.pathname)?.groups };
      return await route.handler(ctx, { ...req, params, query: url.searchParams, user });
    } catch (error) {
      if (error instanceof HttpError) {
        return json(error.status, { error: error.code, message: error.message });
      }
      ctx.log.error("request failed", { method: req.method, path: url.pathname, error: String(error) });
      return json(500, { error: "internal", message: "Something went wrong on our side" });
    }
  };

  return { handle };
};
