import { assertNonNegativeIntegerCents } from "@grant-review/core";
import type { AuthContext } from "../auth.ts";
import type { IntakeDb } from "../db/schema.ts";
import { jsonResponse } from "../http.ts";
import type { ApiResponse } from "../http.ts";
import { getApplicationById } from "../store/application-store.ts";
import { getCycleForFoundation, insertCommitteeDecisions } from "../store/cycle-store.ts";

const VALID_RECOMMENDATIONS = new Set(["approve", "reject", "defer"]);

interface ImportDecisionItem {
  applicationId: string;
  recommendation: "approve" | "reject" | "defer";
  grantAmountCents: number;
  rationale: string;
}

export function handleImportDecisions(
  db: IntakeDb,
  auth: AuthContext,
  cycleId: string,
  body: unknown,
  nowIso: string,
): ApiResponse {
  const cycle = getCycleForFoundation(db, cycleId, auth.foundationId);
  if (!cycle) return jsonResponse(404, { error: `Cycle not found: ${cycleId}` });

  if (!body || typeof body !== "object" || !Array.isArray((body as Record<string, unknown>).decisions)) {
    return jsonResponse(400, { error: "Request body must contain a decisions array" });
  }

  const rawDecisions = (body as { decisions: unknown[] }).decisions;
  const validated: ImportDecisionItem[] = [];

  for (let i = 0; i < rawDecisions.length; i += 1) {
    const entry = rawDecisions[i];
    if (!entry || typeof entry !== "object") {
      return jsonResponse(400, { error: `Decision at index ${i} must be an object` });
    }
    const item = entry as Record<string, unknown>;
    const applicationId = typeof item.applicationId === "string" ? item.applicationId.trim() : "";
    const recommendation = typeof item.recommendation === "string" ? item.recommendation : "";
    const grantAmountCents = item.grantAmountCents;
    const rationale = typeof item.rationale === "string" ? item.rationale : "";

    if (!applicationId) return jsonResponse(400, { error: `Decision at index ${i} is missing applicationId` });
    if (!VALID_RECOMMENDATIONS.has(recommendation)) {
      return jsonResponse(400, {
        error: `Decision at index ${i} has invalid recommendation "${recommendation}"; expected one of approve, reject, defer`,
      });
    }
    if (typeof grantAmountCents !== "number") {
      return jsonResponse(400, { error: `Decision at index ${i} is missing integer grantAmountCents` });
    }
    try {
      assertNonNegativeIntegerCents(grantAmountCents, "grantAmountCents");
    } catch (err) {
      return jsonResponse(400, { error: err instanceof Error ? err.message : "Invalid grantAmountCents" });
    }

    const app = getApplicationById(db, applicationId);
    if (!app || app.foundationId !== auth.foundationId || app.cycleId !== cycleId) {
      return jsonResponse(404, { error: `Application ${applicationId} not found in cycle ${cycleId}` });
    }
    validated.push({
      applicationId,
      recommendation: recommendation as ImportDecisionItem["recommendation"],
      grantAmountCents,
      rationale,
    });
  }

  insertCommitteeDecisions(db, cycleId, validated, nowIso);
  return jsonResponse(201, { cycleId, importedCount: validated.length });
}
