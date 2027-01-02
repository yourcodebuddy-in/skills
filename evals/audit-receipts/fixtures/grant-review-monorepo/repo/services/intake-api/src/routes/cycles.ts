import { DatabaseSync } from "node:sqlite";
import type { AuthContext } from "../auth.ts";
import { jsonResponse } from "../http.ts";
import type { ApiResponse } from "../http.ts";
import { buildDailySubmissionRollup } from "../reports/daily-rollup.ts";

interface CycleDbRow {
  id: string;
  foundation_id: string;
  name: string;
  budget_cents: number;
  opens_at: string;
  closes_at: string;
  status: string;
}

export function handleListCycles(db: DatabaseSync, auth: AuthContext): ApiResponse {
  if (!(db instanceof DatabaseSync)) return jsonResponse(500, { error: "Database unavailable" });
  const rows = db
    .prepare(`SELECT id, foundation_id, name, budget_cents, opens_at, closes_at, status FROM cycles WHERE foundation_id = ? ORDER BY opens_at DESC`)
    .all(auth.foundationId) as unknown as CycleDbRow[];
  return jsonResponse(200, {
    cycles: rows.map((row) => ({
      id: row.id, foundationId: row.foundation_id, name: row.name,
      budgetCents: row.budget_cents, opensAt: row.opens_at, closesAt: row.closes_at, status: row.status,
    })),
  });
}

export function handleGetCycleRollup(db: DatabaseSync, auth: AuthContext, cycleId: string): ApiResponse {
  const cycle = db
    .prepare(`SELECT id, name FROM cycles WHERE id = ? AND foundation_id = ?`)
    .get(cycleId, auth.foundationId) as { id: string; name: string } | undefined;
  if (!cycle) return jsonResponse(404, { error: `Cycle not found: ${cycleId}` });

  const rows = db
    .prepare(`SELECT submitted_at, requested_amount_cents FROM applications WHERE foundation_id = ? AND cycle_id = ?`)
    .all(auth.foundationId, cycleId) as unknown as Array<{ submitted_at: string; requested_amount_cents: number }>;

  const daily = buildDailySubmissionRollup(
    rows.map((r) => ({ submittedAt: r.submitted_at, requestedAmountCents: r.requested_amount_cents })),
  );
  return jsonResponse(200, { cycleId: cycle.id, cycleName: cycle.name, daily });
}
