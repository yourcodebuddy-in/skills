import { DatabaseSync } from "node:sqlite";

import { daysBetween, formatCents } from "@shelfwise/circulation";

import type { Ctx } from "../context.ts";
import { sendHtml } from "../http.ts";
import { html } from "../views/html.ts";
import { page } from "../views/layout.ts";

type OverdueRow = {
  card_number: string;
  family_name: string;
  given_name: string;
  title: string;
  barcode: string;
  branch: string;
  due_on: string;
};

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

const OVERDUE_HEADER = ["card", "patron", "title", "barcode", "branch", "due", "days_overdue"];

/** Everything overdue in the staff member's library, for the weekly phone round and the board report. */
export const overdueCsv = ({ res, staff, config, today }: Ctx): void => {
  const db = new DatabaseSync(config.databasePath, { readOnly: true });
  try {
    const rows = db
      .prepare(
        `SELECT members.card_number, members.family_name, members.given_name, titles.name AS title,
                items.barcode, branches.name AS branch, loans.due_on
         FROM loans
         JOIN members ON members.id = loans.member_id
         JOIN items ON items.id = loans.item_id
         JOIN titles ON titles.id = items.title_id
         JOIN branches ON branches.id = loans.branch_id
         WHERE loans.library_id = ? AND loans.status = 'out' AND loans.due_on < ?
         ORDER BY loans.due_on, members.family_name`,
      )
      .all(staff.libraryId, today) as OverdueRow[];
    const lines = rows.map((row) =>
      [
        row.card_number,
        `${row.given_name} ${row.family_name}`,
        row.title,
        row.barcode,
        row.branch,
        row.due_on,
        daysBetween(row.due_on, today),
      ].join(","),
    );
    res.writeHead(200, {
      "content-type": "text/csv; charset=utf-8",
      "content-disposition": `attachment; filename="overdue-${today}.csv"`,
    });
    res.end([OVERDUE_HEADER.join(","), ...lines].join("\r\n"));
  } finally {
    db.close();
  }
};
