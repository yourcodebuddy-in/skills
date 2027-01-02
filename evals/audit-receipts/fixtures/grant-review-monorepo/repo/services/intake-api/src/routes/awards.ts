import { assertNonNegativeIntegerCents } from "@grant-review/core";
import type { AuthContext } from "../auth.ts";
import type { IntakeDb } from "../db/schema.ts";
import { jsonResponse } from "../http.ts";
import type { ApiResponse } from "../http.ts";
import { getApplicationById } from "../store/application-store.ts";
import { createAward, disburseAwardTranche } from "../store/award-store.ts";
import type { OnDisbursementPrepared } from "../store/award-store.ts";

export function handleCreateAward(db: IntakeDb, auth: AuthContext, body: unknown, nowIso: string): ApiResponse {
  if (!body || typeof body !== "object") return jsonResponse(400, { error: "Request body must be a JSON object" });
  const payload = body as Record<string, unknown>;
  const applicationId = typeof payload.applicationId === "string" ? payload.applicationId.trim() : "";
  const totalAmountCents = payload.totalAmountCents;
  const trancheCount = payload.trancheCount;

  if (!applicationId || typeof totalAmountCents !== "number" || typeof trancheCount !== "number") {
    return jsonResponse(400, { error: "applicationId, totalAmountCents, and trancheCount are required" });
  }
  if (!Number.isSafeInteger(trancheCount) || trancheCount < 1) {
    return jsonResponse(400, { error: "trancheCount must be a positive integer" });
  }
  try {
    assertNonNegativeIntegerCents(totalAmountCents, "totalAmountCents");
  } catch (err) {
    return jsonResponse(400, { error: err instanceof Error ? err.message : "Invalid totalAmountCents" });
  }

  const app = getApplicationById(db, applicationId);
  if (!app || app.foundationId !== auth.foundationId) return jsonResponse(404, { error: "Application not found" });

  const award = createAward(db, {
    foundationId: auth.foundationId,
    cycleId: app.cycleId,
    applicationId: app.id,
    totalAmountCents,
    trancheCount,
    createdAt: nowIso,
  });
  return jsonResponse(201, { award });
}

export async function handleDisburseAward(
  db: IntakeDb,
  auth: AuthContext,
  awardId: string,
  headers: Record<string, string | undefined>,
  body: unknown,
  nowIso: string,
  onPrepared?: OnDisbursementPrepared,
): Promise<ApiResponse> {
  if (!body || typeof body !== "object") return jsonResponse(400, { error: "Request body must be a JSON object" });
  const payload = body as Record<string, unknown>;
  const trancheIndex = payload.trancheIndex;
  const amountCents = payload.amountCents;

  if (typeof trancheIndex !== "number" || !Number.isSafeInteger(trancheIndex) || trancheIndex < 1) {
    return jsonResponse(400, { error: "trancheIndex must be a positive integer" });
  }
  if (typeof amountCents !== "number") {
    return jsonResponse(400, { error: "amountCents must be a non-negative integer" });
  }

  const idempotencyKey = headers["idempotency-key"] ?? headers["Idempotency-Key"] ?? null;
  const result = await disburseAwardTranche(
    db,
    { foundationId: auth.foundationId, awardId, trancheIndex, amountCents, idempotencyKey, disbursedAt: nowIso },
    onPrepared,
  );
  if (result.status === "not_found") return jsonResponse(404, { error: "Award not found" });
  if (result.status === "budget_exceeded") return jsonResponse(409, { error: "Cycle budget exceeded for requested disbursement" });
  if (result.status === "replayed") return jsonResponse(200, { replayed: true, disbursement: result.disbursement });
  return jsonResponse(201, { replayed: false, disbursement: result.disbursement });
}
