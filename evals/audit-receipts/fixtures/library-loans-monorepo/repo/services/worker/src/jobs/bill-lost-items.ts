import { addDays, LOST_AFTER_DAYS, lostItemCharge } from "@shelfwise/circulation";
import type { LostBilledPayload } from "@shelfwise/circulation";

import { markMissing } from "../catalog.ts";
import type { JobContext } from "../context.ts";

type LostRow = {
  loan_id: number;
  library_id: number;
  member_id: number;
  item_id: number;
  barcode: string;
  replacement_cents: number | null;
  title: string;
};

/** Loans this far overdue are treated as lost: the patron is billed and the catalogue told. */
export const run = async ({ db, now, today, catalogUrl, log }: JobContext): Promise<void> => {
  const rows = db
    .prepare(
      `SELECT loans.id AS loan_id, loans.library_id, loans.member_id, loans.item_id,
              items.barcode, items.replacement_cents, titles.name AS title
       FROM loans
       JOIN items ON items.id = loans.item_id
       JOIN titles ON titles.id = items.title_id
       WHERE loans.status = 'out' AND loans.due_on <= ?
       ORDER BY loans.id`,
    )
    .all(addDays(today, -LOST_AFTER_DAYS)) as LostRow[];

  for (const row of rows) {
    const amountCents = lostItemCharge(row.replacement_cents);
    db.prepare(
      `INSERT INTO fines (library_id, member_id, loan_id, reason, amount_cents, created_on)
       VALUES (?, ?, ?, 'lost', ?, ?)`,
    ).run(row.library_id, row.member_id, row.loan_id, amountCents, today);
    const payload: LostBilledPayload = { title: row.title, amountCents };
    db.prepare(
      "INSERT INTO outbox (library_id, member_id, kind, payload, created_at) VALUES (?, ?, 'lost-billed', ?, ?)",
    ).run(row.library_id, row.member_id, JSON.stringify(payload), now.toISOString());

    await markMissing(catalogUrl, row.barcode);

    db.prepare("UPDATE loans SET status = 'lost' WHERE id = ?").run(row.loan_id);
    db.prepare("UPDATE items SET status = 'lost' WHERE id = ?").run(row.item_id);
  }
  log(`bill-lost-items: ${rows.length} billed`);
};
