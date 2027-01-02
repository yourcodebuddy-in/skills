import type { IntakeDb } from "./db/schema.ts";
import { authenticateRequest } from "./auth.ts";
import { jsonResponse, normalizeHeaders, parseUrl } from "./http.ts";
import type { ApiRequest, ApiResponse } from "./http.ts";
import { handleCreateApplication, handleGetApplication, handleListApplications } from "./routes/applications.ts";
import { handleCreateAward, handleDisburseAward } from "./routes/awards.ts";
import { handleGetCommitteeAgenda } from "./routes/committee.ts";
import { handleGetCycleRollup, handleListCycles } from "./routes/cycles.ts";
import { handleImportDecisions } from "./routes/decisions.ts";
import { handleSubmitScore } from "./routes/scores.ts";
import type { OnDisbursementPrepared } from "./store/award-store.ts";

export interface IntakeAppOptions {
  now?: () => string;
  onDisbursementPrepared?: OnDisbursementPrepared;
}

export interface IntakeApp {
  handle(req: ApiRequest): Promise<ApiResponse>;
}

export function createIntakeApp(db: IntakeDb, options: IntakeAppOptions = {}): IntakeApp {
  const now = options.now ?? (() => new Date().toISOString());

  return {
    async handle(req: ApiRequest): Promise<ApiResponse> {
      const headers = normalizeHeaders(req.headers);
      const { pathname, searchParams } = parseUrl(req.url);
      if (req.method === "GET" && pathname === "/health") return jsonResponse(200, { status: "ok" });

      const auth = authenticateRequest(db, headers);
      if (!auth) return jsonResponse(401, { error: "Missing or invalid Bearer API key" });

      if (req.method === "GET" && pathname === "/api/applications") return handleListApplications(db, auth, searchParams);
      if (req.method === "POST" && pathname === "/api/applications") return handleCreateApplication(db, auth, req.body, now());

      const appScoreMatch = /^\/api\/applications\/([^/]+)\/scores$/.exec(pathname);
      if (req.method === "POST" && appScoreMatch) return handleSubmitScore(db, auth, decodeURIComponent(appScoreMatch[1]), req.body, now());

      const appByIdMatch = /^\/api\/applications\/([^/]+)$/.exec(pathname);
      if (req.method === "GET" && appByIdMatch) return handleGetApplication(db, auth, decodeURIComponent(appByIdMatch[1]));

      if (req.method === "GET" && pathname === "/api/cycles") return handleListCycles(db, auth);

      const rollupMatch = /^\/api\/cycles\/([^/]+)\/rollup$/.exec(pathname);
      if (req.method === "GET" && rollupMatch) return handleGetCycleRollup(db, auth, decodeURIComponent(rollupMatch[1]));

      const agendaMatch = /^\/api\/cycles\/([^/]+)\/committee-agenda$/.exec(pathname);
      if (req.method === "GET" && agendaMatch) return handleGetCommitteeAgenda(db, auth, decodeURIComponent(agendaMatch[1]));

      const decisionsMatch = /^\/api\/cycles\/([^/]+)\/decisions\/import$/.exec(pathname);
      if (req.method === "POST" && decisionsMatch) {
        return handleImportDecisions(db, auth, decodeURIComponent(decisionsMatch[1]), req.body, now());
      }

      if (req.method === "POST" && pathname === "/api/awards") return handleCreateAward(db, auth, req.body, now());

      const disburseMatch = /^\/api\/awards\/([^/]+)\/disburse$/.exec(pathname);
      if (req.method === "POST" && disburseMatch) {
        return handleDisburseAward(db, auth, decodeURIComponent(disburseMatch[1]), headers, req.body, now(), options.onDisbursementPrepared);
      }

      return jsonResponse(404, { error: `Route not found: ${req.method} ${pathname}` });
    },
  };
}
