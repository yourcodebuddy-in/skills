import type { DatabaseSync } from "node:sqlite";

import type { CalendarDate, Loan } from "@shelfwise/circulation";

type LoanRow = {
  id: number;
  item_id: number;
  member_id: number | null;
  library_id: number;
  branch_id: number;
  checked_out_on: string;
  due_on: string;
  returned_on: string | null;
  status: Loan["status"];
};

export type LoanWithTitle = Loan & { title: string; barcode: string };

const toLoan = (row: LoanRow): Loan => ({
  id: row.id,
  itemId: row.item_id,
  memberId: row.member_id,
  libraryId: row.library_id,
  branchId: row.branch_id,
  checkedOutOn: row.checked_out_on,
  dueOn: row.due_on,
  returnedOn: row.returned_on,
  status: row.status,
});

export const loanStore = (db: DatabaseSync) => ({
  openForItem: (itemId: number): Loan | undefined => {
    const row = db.prepare("SELECT * FROM loans WHERE item_id = ? AND status = 'out'").get(itemId);
    return row ? toLoan(row as LoanRow) : undefined;
  },

  countOpen: (memberId: number): number => {
    const row = db.prepare("SELECT COUNT(*) AS count FROM loans WHERE member_id = ? AND status = 'out'").get(memberId);
    return Number((row as { count: number }).count);
  },

  listOpenForMember: (libraryId: number, memberId: number): LoanWithTitle[] => {
    const rows = db
      .prepare(
        `SELECT loans.*, titles.name AS title, items.barcode
         FROM loans
         JOIN items ON items.id = loans.item_id
         JOIN titles ON titles.id = items.title_id
         WHERE loans.library_id = ? AND loans.member_id = ? AND loans.status = 'out'
         ORDER BY loans.due_on`,
      )
      .all(libraryId, memberId) as (LoanRow & { title: string; barcode: string })[];
    return rows.map((row) => ({ ...toLoan(row), title: row.title, barcode: row.barcode }));
  },

  create: (loan: {
    libraryId: number;
    branchId: number;
    itemId: number;
    memberId: number;
    checkedOutOn: CalendarDate;
    dueOn: CalendarDate;
  }): number => {
    const result = db
      .prepare(
        `INSERT INTO loans (library_id, branch_id, item_id, member_id, checked_out_on, due_on)
         VALUES (?, ?, ?, ?, ?, ?)`,
      )
      .run(loan.libraryId, loan.branchId, loan.itemId, loan.memberId, loan.checkedOutOn, loan.dueOn);
    return Number(result.lastInsertRowid);
  },

  /** Closes a loan. The borrower is cleared, so a returned loan no longer says who had the item. */
  close: (id: number, returnedOn: CalendarDate): void => {
    db.prepare("UPDATE loans SET status = 'returned', returned_on = ?, member_id = NULL WHERE id = ?").run(
      returnedOn,
      id,
    );
  },
});
