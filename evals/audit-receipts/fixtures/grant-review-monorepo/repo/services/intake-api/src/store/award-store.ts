import { randomUUID } from "node:crypto";
import type { DatabaseSync } from "node:sqlite";
import { assertNonNegativeIntegerCents } from "@grant-review/core";

export interface AwardRecord {
  id: string;
  foundationId: string;
  cycleId: string;
  applicationId: string;
  totalAmountCents: number;
  trancheCount: number;
  createdAt: string;
}

export interface DisbursementRecord {
  id: string;
  awardId: string;
  cycleId: string;
  trancheIndex: number;
  amountCents: number;
  idempotencyKey: string | null;
  disbursedAt: string;
}

export type OnDisbursementPrepared = (ctx: {
  awardId: string;
  cycleId: string;
  trancheIndex: number;
  amountCents: number;
  idempotencyKey: string | null;
}) => Promise<void>;

interface AwardRow {
  id: string; foundation_id: string; cycle_id: string; application_id: string;
  total_amount_cents: number; tranche_count: number; created_at: string;
}

interface DisbursementRow {
  id: string; award_id: string; cycle_id: string; tranche_index: number;
  amount_cents: number; idempotency_key: string | null; disbursed_at: string;
}

function mapDisbursement(row: DisbursementRow): DisbursementRecord {
  return {
    id: row.id, awardId: row.award_id, cycleId: row.cycle_id,
    trancheIndex: row.tranche_index, amountCents: row.amount_cents,
    idempotencyKey: row.idempotency_key, disbursedAt: row.disbursed_at,
  };
}

export function createAward(db: DatabaseSync, input: Omit<AwardRecord, "id">): AwardRecord {
  assertNonNegativeIntegerCents(input.totalAmountCents, "totalAmountCents");
  const id = `awd_${randomUUID().slice(0, 12)}`;
  db.prepare(
    `INSERT INTO awards (id, foundation_id, cycle_id, application_id, total_amount_cents, tranche_count, created_at)
     VALUES (?, ?, ?, ?, ?, ?, ?)`,
  ).run(id, input.foundationId, input.cycleId, input.applicationId, input.totalAmountCents, input.trancheCount, input.createdAt);
  return { id, ...input };
}

export function getAwardById(db: DatabaseSync, foundationId: string, awardId: string): AwardRecord | null {
  const row = db
    .prepare(`SELECT id, foundation_id, cycle_id, application_id, total_amount_cents, tranche_count, created_at FROM awards WHERE id = ? AND foundation_id = ?`)
    .get(awardId, foundationId) as AwardRow | undefined;
  if (!row) return null;
  return {
    id: row.id, foundationId: row.foundation_id, cycleId: row.cycle_id,
    applicationId: row.application_id, totalAmountCents: row.total_amount_cents,
    trancheCount: row.tranche_count, createdAt: row.created_at,
  };
}

export function listDisbursementsForAward(db: DatabaseSync, awardId: string): DisbursementRecord[] {
  const rows = db
    .prepare(`SELECT id, award_id, cycle_id, tranche_index, amount_cents, idempotency_key, disbursed_at FROM disbursements WHERE award_id = ? ORDER BY tranche_index ASC, disbursed_at ASC`)
    .all(awardId) as unknown as DisbursementRow[];
  return rows.map(mapDisbursement);
}

export async function disburseAwardTranche(
  db: DatabaseSync,
  input: {
    foundationId: string; awardId: string; trancheIndex: number;
    amountCents: number; idempotencyKey: string | null; disbursedAt: string;
  },
  onPrepared?: OnDisbursementPrepared,
): Promise<{ status: "created" | "replayed" | "budget_exceeded" | "not_found"; disbursement?: DisbursementRecord }> {
  assertNonNegativeIntegerCents(input.amountCents, "amountCents");
  const award = getAwardById(db, input.foundationId, input.awardId);
  if (!award) return { status: "not_found" };

  if (input.idempotencyKey) {
    const existing = db
      .prepare(`SELECT id, award_id, cycle_id, tranche_index, amount_cents, idempotency_key, disbursed_at FROM disbursements WHERE award_id = ? AND idempotency_key = ?`)
      .get(input.awardId, input.idempotencyKey) as DisbursementRow | undefined;
    if (existing) return { status: "replayed", disbursement: mapDisbursement(existing) };
  }

  const cycleRow = db
    .prepare(`SELECT budget_cents FROM cycles WHERE id = ? AND foundation_id = ?`)
    .get(award.cycleId, input.foundationId) as { budget_cents: number } | undefined;
  const spentRow = db
    .prepare(`SELECT COALESCE(SUM(amount_cents), 0) AS total_spent FROM disbursements WHERE cycle_id = ?`)
    .get(award.cycleId) as { total_spent: number };

  if (!cycleRow || spentRow.total_spent + input.amountCents > cycleRow.budget_cents) {
    return { status: "budget_exceeded" };
  }

  if (onPrepared) {
    await onPrepared({
      awardId: award.id, cycleId: award.cycleId, trancheIndex: input.trancheIndex,
      amountCents: input.amountCents, idempotencyKey: input.idempotencyKey,
    });
  }

  const id = `dsb_${randomUUID().slice(0, 12)}`;
  db.prepare(
    `INSERT INTO disbursements (id, award_id, cycle_id, tranche_index, amount_cents, idempotency_key, disbursed_at)
     VALUES (?, ?, ?, ?, ?, ?, ?)`,
  ).run(id, award.id, award.cycleId, input.trancheIndex, input.amountCents, input.idempotencyKey, input.disbursedAt);

  return {
    status: "created",
    disbursement: {
      id, awardId: award.id, cycleId: award.cycleId, trancheIndex: input.trancheIndex,
      amountCents: input.amountCents, idempotencyKey: input.idempotencyKey, disbursedAt: input.disbursedAt,
    },
  };
}
