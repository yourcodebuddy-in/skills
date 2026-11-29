import type { Db } from "../db.ts";
import type { ClaimRow, LineRow } from "./claims.ts";

export interface CategoryTotal {
  category: string;
  lines: number;
  totalMinor: number;
}

/** Approved and paid spending per category for lines dated between two days. */
export const categoryTotals = (db: Db, companyId: number, from: string, to: string): CategoryTotal[] =>
  db
    .prepare(
      `SELECT claim_lines.category AS category, COUNT(*) AS lines, SUM(claim_lines.converted_minor) AS totalMinor
       FROM claim_lines JOIN claims ON claims.id = claim_lines.claim_id
       WHERE claims.company_id = ? AND claims.status IN ('approved', 'paid')
         AND claim_lines.date BETWEEN ? AND ?
       GROUP BY claim_lines.category
       ORDER BY claim_lines.category`,
    )
    .all(companyId, from, to) as unknown as CategoryTotal[];

const EXPORT_WHERE = `claims.company_id = ? AND claims.status IN ('approved', 'paid')
  AND claim_lines.date BETWEEN ? AND ? AND claim_lines.removed = 0`;

export const exportClaims = (db: Db, companyId: number, from: string, to: string): ClaimRow[] =>
  db
    .prepare(
      `SELECT DISTINCT claims.* FROM claims JOIN claim_lines ON claim_lines.claim_id = claims.id
       WHERE ${EXPORT_WHERE} ORDER BY claims.id`,
    )
    .all(companyId, from, to) as unknown as ClaimRow[];

export const exportLines = (db: Db, companyId: number, from: string, to: string): LineRow[] =>
  db
    .prepare(
      `SELECT claim_lines.* FROM claim_lines JOIN claims ON claims.id = claim_lines.claim_id
       WHERE ${EXPORT_WHERE} ORDER BY claim_lines.claim_id, claim_lines.line_no`,
    )
    .all(companyId, from, to) as unknown as LineRow[];
