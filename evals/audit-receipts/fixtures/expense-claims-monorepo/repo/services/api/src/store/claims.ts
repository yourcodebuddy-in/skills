import type { ClaimEvaluation, ClaimStatus, ClaimSummary, ExpenseLine } from "@outlay/policy";
import { type Db, transaction } from "../db.ts";
import { notifyApprovers } from "../services/notifications.ts";
import { recordEvent } from "./events.ts";

export interface ClaimRow {
  id: number;
  company_id: number;
  employee_id: number;
  number: string;
  title: string;
  status: ClaimStatus;
  currency: string;
  total_minor: number;
  approvals_required: number;
  created_at: string;
  submitted_at: number | null;
  paid_at: string | null;
  deleted_at: string | null;
}

export interface LineRow {
  id: number;
  claim_id: number;
  line_no: number;
  date: string;
  category: ExpenseLine["category"];
  description: string;
  amount_minor: number;
  currency: string;
  converted_minor: number | null;
  rate: number | null;
  receipt_id: number | null;
  removed: number;
}

interface SummaryRow extends ClaimRow {
  employee_name: string;
  approvals: number;
}

const SUMMARY_SELECT = `
  SELECT claims.*, users.name AS employee_name,
         (SELECT COUNT(*) FROM approvals WHERE approvals.claim_id = claims.id) AS approvals
  FROM claims JOIN users ON users.id = claims.employee_id`;

const ORDER_BY: Readonly<Record<string, string>> = Object.freeze({
  newest: "claims.id DESC",
  oldest: "claims.id ASC",
  amount: "claims.total_minor DESC, claims.id DESC",
  employee: "users.name COLLATE NOCASE ASC, claims.id DESC",
});

export const SORTS = Object.keys(ORDER_BY);

const toSummary = (row: SummaryRow): ClaimSummary => ({
  id: row.id,
  number: row.number,
  employeeId: row.employee_id,
  employeeName: row.employee_name,
  title: row.title,
  status: row.status,
  totalMinor: row.total_minor,
  currency: row.currency,
  submittedAt: row.submitted_at,
  approvals: row.approvals,
  approvalsRequired: row.approvals_required,
});

export const getClaim = (db: Db, companyId: number, id: number): ClaimRow | undefined =>
  db.prepare("SELECT * FROM claims WHERE id = ? AND company_id = ?").get(id, companyId) as ClaimRow | undefined;

export const getClaimById = (db: Db, id: number): ClaimRow | undefined =>
  db.prepare("SELECT * FROM claims WHERE id = ?").get(id) as ClaimRow | undefined;

export const getSummary = (db: Db, claim: ClaimRow): ClaimSummary =>
  toSummary(db.prepare(`${SUMMARY_SELECT} WHERE claims.id = ?`).get(claim.id) as unknown as SummaryRow);

export const listClaims = (
  db: Db,
  companyId: number,
  filter: { employeeId?: number; status?: string; sort?: string },
): ClaimSummary[] => {
  const order = filter.sort && Object.hasOwn(ORDER_BY, filter.sort) ? ORDER_BY[filter.sort] : ORDER_BY.newest;
  const rows = db
    .prepare(
      `${SUMMARY_SELECT}
       WHERE claims.company_id = ? AND claims.status != 'deleted'
         AND (? IS NULL OR claims.employee_id = ?) AND (? IS NULL OR claims.status = ?)
       ORDER BY ${order}`,
    )
    .all(
      companyId,
      filter.employeeId ?? null,
      filter.employeeId ?? null,
      filter.status ?? null,
      filter.status ?? null,
    ) as unknown as SummaryRow[];
  return rows.map(toSummary);
};

export const getLines = (db: Db, claimId: number): LineRow[] =>
  db.prepare("SELECT * FROM claim_lines WHERE claim_id = ? ORDER BY line_no").all(claimId) as unknown as LineRow[];

export const toExpenseLine = (line: LineRow): ExpenseLine => ({
  date: line.date,
  category: line.category,
  description: line.description,
  amountMinor: line.amount_minor,
  currency: line.currency,
  receiptId: line.receipt_id,
});

/** What the claim pays out: every line still on it, in the company currency. */
export const claimTotal = (lines: readonly LineRow[]): number =>
  lines.filter((line) => !line.removed).reduce((sum, line) => sum + (line.converted_minor ?? 0), 0);

export const createDraft = (
  db: Db,
  draft: { companyId: number; employeeId: number; title: string; currency: string; lines: readonly ExpenseLine[] },
  now: Date,
): number =>
  transaction(db, () => {
    const id = Number(
      db
        .prepare("INSERT INTO claims (company_id, employee_id, title, currency, created_at) VALUES (?, ?, ?, ?, ?)")
        .run(draft.companyId, draft.employeeId, draft.title, draft.currency, now.toISOString()).lastInsertRowid,
    );
    db.prepare("UPDATE claims SET number = ? WHERE id = ?").run(`EXP-${String(id).padStart(5, "0")}`, id);
    const insert = db.prepare(
      `INSERT INTO claim_lines (claim_id, line_no, date, category, description, amount_minor, currency)
       VALUES (?, ?, ?, ?, ?, ?, ?)`,
    );
    for (const [index, line] of draft.lines.entries()) {
      insert.run(id, index + 1, line.date, line.category, line.description, line.amountMinor, line.currency);
    }
    recordEvent(db, { claimId: id, actor: `user:${draft.employeeId}`, kind: "created" }, now);
    return id;
  });

export const setLineReceipt = (db: Db, claimId: number, lineNo: number, receiptId: number): boolean =>
  db.prepare("UPDATE claim_lines SET receipt_id = ? WHERE claim_id = ? AND line_no = ?").run(receiptId, claimId, lineNo)
    .changes === 1;

export const submitClaim = (db: Db, claim: ClaimRow, evaluation: ClaimEvaluation, actor: string, now: Date): void =>
  transaction(db, () => {
    const update = db.prepare("UPDATE claim_lines SET converted_minor = ?, rate = ? WHERE claim_id = ? AND line_no = ?");
    for (const line of evaluation.lines) {
      update.run(line.amountMinor, line.rate, claim.id, line.line);
    }
    db.prepare(
      `UPDATE claims SET status = 'submitted', total_minor = ?, approvals_required = ?, submitted_at = ?
       WHERE id = ?`,
    ).run(evaluation.totalMinor, evaluation.approvalsRequired, Math.floor(now.getTime() / 1000), claim.id);
    db.prepare("DELETE FROM approvals WHERE claim_id = ?").run(claim.id);
    recordEvent(db, { claimId: claim.id, actor, kind: "submitted" }, now);
    notifyApprovers(db, claim.id, now);
  });

export const removeLine = (db: Db, claim: ClaimRow, lineNo: number, actor: string, reason: string, now: Date): boolean =>
  transaction(db, () => {
    const changed = db
      .prepare("UPDATE claim_lines SET removed = 1 WHERE claim_id = ? AND line_no = ? AND removed = 0")
      .run(claim.id, lineNo).changes;
    if (changed === 0) {
      return false;
    }
    db.prepare("UPDATE claims SET total_minor = ? WHERE id = ?").run(claimTotal(getLines(db, claim.id)), claim.id);
    recordEvent(db, { claimId: claim.id, actor, kind: "line_removed", detail: `line ${lineNo}: ${reason}` }, now);
    return true;
  });

export const approvedBy = (db: Db, claimId: number): number[] =>
  (db.prepare("SELECT user_id FROM approvals WHERE claim_id = ? ORDER BY created_at").all(claimId) as { user_id: number }[]).map(
    (row) => row.user_id,
  );

/** Records an approval and returns how many the claim now has. Approves the claim when it has enough. */
export const addApproval = (db: Db, claim: ClaimRow, userId: number, now: Date): number =>
  transaction(db, () => {
    db.prepare("INSERT INTO approvals (claim_id, user_id, created_at) VALUES (?, ?, ?)").run(
      claim.id,
      userId,
      now.toISOString(),
    );
    const { count } = db.prepare("SELECT COUNT(*) AS count FROM approvals WHERE claim_id = ?").get(claim.id) as {
      count: number;
    };
    if (count >= claim.approvals_required) {
      db.prepare("UPDATE claims SET status = 'approved' WHERE id = ?").run(claim.id);
    }
    recordEvent(
      db,
      { claimId: claim.id, actor: `user:${userId}`, kind: "approved", detail: `${count} of ${claim.approvals_required}` },
      now,
    );
    return count;
  });

export const rejectClaim = (db: Db, claim: ClaimRow): void => {
  db.prepare("UPDATE claims SET status = 'rejected' WHERE id = ?").run(claim.id);
  db.prepare("DELETE FROM approvals WHERE claim_id = ?").run(claim.id);
};

export const deleteClaim = (db: Db, claim: ClaimRow, actor: string, now: Date): void =>
  transaction(db, () => {
    db.prepare("UPDATE claims SET status = 'deleted', deleted_at = ? WHERE id = ?").run(now.toISOString(), claim.id);
    recordEvent(db, { claimId: claim.id, actor, kind: "deleted" }, now);
  });

export const listPayable = (db: Db): ClaimRow[] =>
  db.prepare("SELECT * FROM claims WHERE status = 'approved' ORDER BY id").all() as unknown as ClaimRow[];

export const markPaid = (db: Db, claim: ClaimRow, bankReference: string, now: Date): void =>
  transaction(db, () => {
    db.prepare("UPDATE claims SET status = 'paid', paid_at = ? WHERE id = ?").run(now.toISOString(), claim.id);
    db.prepare(
      "INSERT INTO payouts (claim_id, amount_minor, currency, bank_reference, created_at) VALUES (?, ?, ?, ?, ?)",
    ).run(claim.id, claim.total_minor, claim.currency, bankReference, now.toISOString());
    recordEvent(db, { claimId: claim.id, actor: "system", kind: "paid", detail: bankReference }, now);
  });
