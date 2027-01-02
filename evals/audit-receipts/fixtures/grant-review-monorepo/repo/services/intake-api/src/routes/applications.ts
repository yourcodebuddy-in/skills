import { randomUUID } from "node:crypto";
import { assertNonNegativeIntegerCents, summarizeApplicationScores } from "@grant-review/core";
import type { AuthContext } from "../auth.ts";
import type { IntakeDb } from "../db/schema.ts";
import { jsonResponse } from "../http.ts";
import type { ApiResponse } from "../http.ts";
import { getApplicationById, insertApplication, listApplications } from "../store/application-store.ts";
import { getCycleForFoundation } from "../store/cycle-store.ts";
import { getLatestScoresForApplication } from "../store/score-store.ts";

export function handleListApplications(db: IntakeDb, auth: AuthContext, searchParams: URLSearchParams): ApiResponse {
  const limitRaw = searchParams.get("limit");
  const offsetRaw = searchParams.get("offset");
  const apps = listApplications(db, {
    foundationId: auth.foundationId,
    cycleId: searchParams.get("cycleId") ?? undefined,
    sortBy: searchParams.get("sortBy") ?? undefined,
    sortDir: searchParams.get("sortDir") ?? undefined,
    limit: limitRaw ? Number(limitRaw) : undefined,
    offset: offsetRaw ? Number(offsetRaw) : undefined,
  });
  return jsonResponse(200, { applications: apps });
}

export function handleGetApplication(db: IntakeDb, _auth: AuthContext, applicationId: string): ApiResponse {
  const app = getApplicationById(db, applicationId);
  if (!app) return jsonResponse(404, { error: "Application not found" });
  const latestScores = getLatestScoresForApplication(db, app.id);
  const summary = summarizeApplicationScores(app.id, latestScores);
  return jsonResponse(200, { application: app, scoreSummary: summary });
}

export function handleCreateApplication(
  db: IntakeDb,
  auth: AuthContext,
  body: unknown,
  nowIso: string,
): ApiResponse {
  if (!body || typeof body !== "object") return jsonResponse(400, { error: "Request body must be a JSON object" });
  const payload = body as Record<string, unknown>;
  const cycleId = typeof payload.cycleId === "string" ? payload.cycleId.trim() : "";
  const organizationId = typeof payload.organizationId === "string" ? payload.organizationId.trim() : "";
  const organizationName = typeof payload.organizationName === "string" ? payload.organizationName.trim() : "";
  const applicantEin = typeof payload.applicantEin === "string" ? payload.applicantEin.trim() : "";
  const title = typeof payload.title === "string" ? payload.title.trim() : "";
  const programArea = typeof payload.programArea === "string" ? payload.programArea.trim() : "general";
  const requestedAmountCents = payload.requestedAmountCents;

  if (!cycleId || !organizationId || !organizationName || !applicantEin || !title) {
    return jsonResponse(400, { error: "Missing required fields: cycleId, organizationId, organizationName, applicantEin, title" });
  }
  if (typeof requestedAmountCents !== "number") return jsonResponse(400, { error: "requestedAmountCents must be an integer" });
  try {
    assertNonNegativeIntegerCents(requestedAmountCents, "requestedAmountCents");
  } catch (err) {
    return jsonResponse(400, { error: err instanceof Error ? err.message : "Invalid amount" });
  }

  const cycle = getCycleForFoundation(db, cycleId, auth.foundationId);
  if (!cycle) return jsonResponse(404, { error: `Cycle not found: ${cycleId}` });
  if (cycle.status === "closed") return jsonResponse(409, { error: `Cycle ${cycleId} is closed for new applications` });

  const application = {
    id: `app_${randomUUID().slice(0, 12)}`,
    foundationId: auth.foundationId,
    cycleId, organizationId, organizationName, applicantEin, title, programArea,
    requestedAmountCents,
    submittedAt: nowIso,
    status: "under_review" as const,
  };
  insertApplication(db, application);
  return jsonResponse(201, { application });
}
