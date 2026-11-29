import { addDays } from "@shelfwise/circulation";
import type { OverduePayload } from "@shelfwise/circulation";

import type { JobContext } from "../context.ts";

type DueRow = { library_id: number; member_id: number; title: string; due_on: string; owed_cents: number };

/** One notice for each item that became overdue today. */
export const run = ({ db, now, today, log }: JobContext): void => {
  const rows = db
    .prepare(
      `SELECT loans.library_id, loans.member_id, titles.name AS title, loans.due_on,
              (SELECT COALESCE(SUM(amount_cents - paid_cents), 0) FROM fines WHERE fines.member_id = loans.member_id) AS owed_cents
       FROM loans
       JOIN items ON items.id = loans.item_id
       JOIN titles ON titles.id = items.title_id
       WHERE loans.status = 'out' AND loans.due_on = ?`,
    )
    .all(addDays(today, -1)) as DueRow[];
  const insert = db.prepare(
    "INSERT INTO outbox (library_id, member_id, kind, payload, created_at) VALUES (?, ?, 'overdue', ?, ?)",
  );
  for (const row of rows) {
    const payload: OverduePayload = { title: row.title, dueOn: row.due_on, owedCents: row.owed_cents };
    insert.run(row.library_id, row.member_id, JSON.stringify(payload), now.toISOString());
  }
  log(`overdue-notices: ${rows.length} queued`);
};
