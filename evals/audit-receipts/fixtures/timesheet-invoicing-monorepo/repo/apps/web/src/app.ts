import type { IncomingMessage, ServerResponse } from "node:http";
import type { DatabaseSync } from "node:sqlite";
import type { Config } from "./config.ts";
import { HttpError, sendJson } from "./http.ts";
import { jsonLogger } from "./log.ts";
import { type Logger, Router } from "./router.ts";
import { registerAccountRoutes } from "./routes/account.ts";
import { registerEntryRoutes } from "./routes/entries.ts";
import { registerExportRoutes } from "./routes/export.ts";
import { registerPageRoutes } from "./routes/pages.ts";
import { registerProjectRoutes } from "./routes/projects.ts";
import { registerReportRoutes } from "./routes/reports.ts";
import { registerTimesheetRoutes } from "./routes/timesheets.ts";

export type App = (req: IncomingMessage, res: ServerResponse) => Promise<void>;

const SAFE_METHODS = new Set(["GET", "HEAD"]);

const sendsJson = (req: IncomingMessage): boolean =>
  (req.headers["content-type"] ?? "").split(";")[0]?.trim().toLowerCase() === "application/json";

export const createApp = (config: Config, db: DatabaseSync, log: Logger = jsonLogger): App => {
  const router = new Router();
  registerAccountRoutes(router);
  registerProjectRoutes(router);
  registerEntryRoutes(router);
  registerTimesheetRoutes(router);
  registerExportRoutes(router);
  registerReportRoutes(router);
  registerPageRoutes(router);

  return async (req, res) => {
    const method = req.method ?? "GET";
    const url = new URL(req.url ?? "/", "http://localhost");
    try {
      if (!SAFE_METHODS.has(method) && url.pathname.startsWith("/api/") && !sendsJson(req)) {
        throw new HttpError(415, "send a JSON body with content-type: application/json");
      }
      const match = router.match(method, url.pathname);
      if (match === null) {
        throw new HttpError(404, "not found");
      }
      if (match === "wrong-method") {
        throw new HttpError(405, `${method} isn't allowed here`);
      }
      await match.handler({ req, res, url, params: match.params, db, config, log });
    } catch (error) {
      if (error instanceof HttpError) {
        sendJson(res, error.status, error.body);
        return;
      }
      log.error("request failed", { method, path: url.pathname, error: error instanceof Error ? error.stack : String(error) });
      if (!res.headersSent) {
        sendJson(res, 500, { error: "something went wrong on our side; it has been logged" });
      }
    }
  };
};
