import { formatMoney } from "@outlay/policy";
import type { ClaimSummary } from "@outlay/policy";

const DATE = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" });

/** "4 Mar 2026" for a time in milliseconds since the epoch. */
export const formatDate = (epochMs: number): string => DATE.format(new Date(epochMs));

/** Lays rows out in columns, the first row as the header. */
export const table = (rows: readonly (readonly string[])[]): string => {
  const widths = rows[0]?.map((_, column) => Math.max(...rows.map((row) => (row[column] ?? "").length))) ?? [];
  return rows
    .map((row) => row.map((cell, column) => cell.padEnd(widths[column] ?? 0)).join("  ").trimEnd())
    .join("\n");
};

export const claimsTable = (claims: readonly ClaimSummary[]): string =>
  table([
    ["Claim", "Submitted", "Title", "Total", "Status"],
    ...claims.map((claim) => [
      claim.number,
      claim.submittedAt === null ? "-" : formatDate(claim.submittedAt),
      claim.title,
      formatMoney(claim.totalMinor, claim.currency),
      claim.status === "submitted" && claim.approvalsRequired > 1
        ? `submitted (${claim.approvals}/${claim.approvalsRequired})`
        : claim.status,
    ]),
  ]);
