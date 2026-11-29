import type { Db } from "../db.ts";
import { exportClaims, exportLines } from "../store/reports.ts";
import { listCompanyUsers } from "../store/users.ts";

export interface ExportRow {
  claim: string;
  employee: string;
  email: string;
  status: string;
  date: string;
  category: string;
  description: string;
  amountMinor: number;
  currency: string;
  convertedMinor: number;
  companyCurrency: string;
  rate: number;
  paidAt: string;
}

export interface Exporter {
  contentType: string;
  render(rows: readonly ExportRow[]): string;
}

export const EXPORT_FORMATS = ["csv", "json"] as const;

/** One row per line of every approved or paid claim with lines dated from `from` to `to`. */
export const buildExportRows = (db: Db, companyId: number, from: string, to: string): ExportRow[] => {
  const claims = exportClaims(db, companyId, from, to);
  const lines = exportLines(db, companyId, from, to);
  const people = new Map(listCompanyUsers(db, companyId).map((user) => [user.id, user]));
  return claims.flatMap((claim) =>
    lines
      .filter((line) => line.claim_id === claim.id)
      .map((line) => ({
        claim: claim.number,
        employee: people.get(claim.employee_id)?.name ?? "",
        email: people.get(claim.employee_id)?.email ?? "",
        status: claim.status,
        date: line.date,
        category: line.category,
        description: line.description,
        amountMinor: line.amount_minor,
        currency: line.currency,
        convertedMinor: line.converted_minor ?? 0,
        companyCurrency: claim.currency,
        rate: line.rate ?? 1,
        paidAt: claim.paid_at ?? "",
      })),
  );
};
