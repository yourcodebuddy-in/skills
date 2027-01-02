import { computeWeightedRubricScore, hasConflictOfInterest } from "@grant-review/core";
import type { CriterionScore } from "@grant-review/core";
import type { AuthContext } from "../auth.ts";
import type { IntakeDb } from "../db/schema.ts";
import { jsonResponse } from "../http.ts";
import type { ApiResponse } from "../http.ts";
import { getApplicationById } from "../store/application-store.ts";
import { getCycleStatusById } from "../store/cycle-store.ts";
import { appendScoreRevision, getReviewerConflicts } from "../store/score-store.ts";

export function handleSubmitScore(
  db: IntakeDb,
  auth: AuthContext,
  applicationId: string,
  body: unknown,
  nowIso: string,
): ApiResponse {
  const app = getApplicationById(db, applicationId);
  if (!app) return jsonResponse(404, { error: "Application not found" });
  if (!body || typeof body !== "object") return jsonResponse(400, { error: "Request body must be a JSON object" });

  const payload = body as Record<string, unknown>;
  const rawCriteria = payload.criteria;
  const comment = typeof payload.comment === "string" ? payload.comment : "";
  if (!Array.isArray(rawCriteria) || rawCriteria.length === 0) {
    return jsonResponse(400, { error: "criteria must be a non-empty array of rubric scores" });
  }

  const criteria = rawCriteria as CriterionScore[];
  let overallScore: number;
  try {
    overallScore = computeWeightedRubricScore(criteria);
  } catch (err) {
    return jsonResponse(400, { error: err instanceof Error ? err.message : "Invalid rubric score" });
  }

  if (getCycleStatusById(db, app.cycleId) === "closed") {
    return jsonResponse(409, { error: `Cycle ${app.cycleId} is closed for scoring` });
  }

  const conflicts = getReviewerConflicts(db, auth.foundationId, auth.reviewerId);
  const conflictMatch = hasConflictOfInterest(auth.reviewerId, app, conflicts);
  if (conflictMatch) {
    return jsonResponse(409, {
      error: "Reviewer has a declared conflict of interest with this applicant",
      reason: conflictMatch.reason,
    });
  }

  const saved = appendScoreRevision(db, {
    applicationId: app.id,
    reviewerId: auth.reviewerId,
    overallScore,
    criteria,
    comment,
    submittedAt: nowIso,
  });
  return jsonResponse(201, { score: saved });
}
