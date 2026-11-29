import { DatabaseSync } from "node:sqlite";

import { formatCents } from "@shelfwise/circulation";

import type { Ctx } from "../context.ts";
import { sendHtml } from "../http.ts";
import { html } from "../views/html.ts";
import { page } from "../views/layout.ts";

type BranchTotal = { branch: string; fines: number; owed_cents: number };

// Reports read through their own read-only connection so a long query can't hold up the desk's writes.
export const finesReport = ({ res, staff, config }: Ctx): void => {
  const db = new DatabaseSync(config.databasePath, { readOnly: true });
  try {
    const totals = db
      .prepare(
        `SELECT branches.name AS branch, COUNT(fines.id) AS fines,
                COALESCE(SUM(fines.amount_cents - fines.paid_cents), 0) AS owed_cents
         FROM branches
         LEFT JOIN loans ON loans.branch_id = branches.id
         LEFT JOIN fines ON fines.loan_id = loans.id AND fines.paid_cents < fines.amount_cents
         WHERE branches.library_id = ?
         GROUP BY branches.id
         ORDER BY branches.name`,
      )
      .all(staff.libraryId) as BranchTotal[];
    sendHtml(
      res,
      200,
      page(
        "Fines report",
        html`<h1>Unpaid fines by branch</h1>
<table>
  <thead><tr><th>Branch</th><th>Fines</th><th>Owed</th></tr></thead>
  <tbody>${totals.map(
    (row) => html`<tr><td>${row.branch}</td><td>${row.fines}</td><td>${formatCents(row.owed_cents)}</td></tr>`,
  )}</tbody>
</table>`,
        staff,
      ),
    );
  } finally {
    db.close();
  }
};
