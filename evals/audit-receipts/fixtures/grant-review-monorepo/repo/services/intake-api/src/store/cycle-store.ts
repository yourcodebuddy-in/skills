import type { DatabaseSync } from "node:sqlite";

export interface CycleSummaryRow {
  id: string;
  foundationId: string;
  name: string;
  budgetCents: number;
  status: string;
}

export function getCycleForFoundation(
  db: DatabaseSync,
  cycleId: string,
  foundationId: string,
): CycleSummaryRow | null {
  const row = db
    .prepare(`SELECT id, foundation_id, name, budget_cents, status FROM cycles WHERE id = ? AND foundation_id = ?`)
    .get(cycleId, foundationId) as
    | { id: string; foundation_id: string; name: string; budget_cents: number; status: string }
    | undefined;
  if (!row) return null;
  return {
    id: row.id,
    foundationId: row.foundation_id,
    name: row.name,
    budgetCents: row.budget_cents,
    status: row.status,
  };
}

export function getCycleStatusById(db: DatabaseSync, cycleId: string): string | null {
  const row = db.prepare(`SELECT status FROM cycles WHERE id = ?`).get(cycleId) as
    | { status: string }
    | undefined;
  return row ? row.status : null;
}

export function insertCommitteeDecisions(
  db: DatabaseSync,
  cycleId: string,
  decisions: ReadonlyArray<{
    applicationId: string;
    recommendation: string;
    grantAmountCents: number;
    rationale: string;
  }>,
  importedAt: string,
): void {
  const stmt = db.prepare(
    `INSERT INTO committee_decisions (cycle_id, application_id, recommendation, grant_amount_cents, rationale, imported_at)
     VALUES (?, ?, ?, ?, ?, ?)`,
  );
  for (const d of decisions) {
    stmt.run(cycleId, d.applicationId, d.recommendation, d.grantAmountCents, d.rationale, importedAt);
  }
}
