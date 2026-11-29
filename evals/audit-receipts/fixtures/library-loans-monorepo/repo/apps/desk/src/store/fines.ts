import type { DatabaseSync } from "node:sqlite";

export type Fine = { id: number; reason: string; amountCents: number; paidCents: number; createdOn: string };

type FineRow = { id: number; reason: string; amount_cents: number; paid_cents: number; created_on: string };

export const fineStore = (db: DatabaseSync) => ({
  owed: (memberId: number): number => {
    const row = db
      .prepare("SELECT COALESCE(SUM(amount_cents - paid_cents), 0) AS owed FROM fines WHERE member_id = ?")
      .get(memberId);
    return Number((row as { owed: number }).owed);
  },

  unpaid: (libraryId: number, memberId: number): Fine[] =>
    (
      db
        .prepare(
          `SELECT * FROM fines WHERE library_id = ? AND member_id = ? AND paid_cents < amount_cents
           ORDER BY created_on`,
        )
        .all(libraryId, memberId) as FineRow[]
    ).map((row) => ({
      id: row.id,
      reason: row.reason,
      amountCents: row.amount_cents,
      paidCents: row.paid_cents,
      createdOn: row.created_on,
    })),

  charge: (fine: {
    libraryId: number;
    memberId: number;
    loanId: number;
    reason: string;
    amountCents: number;
    on: string;
  }): void => {
    db.prepare(
      "INSERT INTO fines (library_id, member_id, loan_id, reason, amount_cents, created_on) VALUES (?, ?, ?, ?, ?, ?)",
    ).run(fine.libraryId, fine.memberId, fine.loanId, fine.reason, fine.amountCents, fine.on);
  },

  /** Records a payment against one fine; a payment larger than what is left pays it off. */
  pay: (libraryId: number, memberId: number, fineId: number, cents: number): boolean => {
    const result = db
      .prepare(
        `UPDATE fines SET paid_cents = MIN(amount_cents, paid_cents + ?)
         WHERE library_id = ? AND member_id = ? AND id = ?`,
      )
      .run(cents, libraryId, memberId, fineId);
    return result.changes === 1;
  },
});
