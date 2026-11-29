import { basename, extname } from "node:path";
import { CATEGORIES, type Category, type ClaimPayload, type ExpenseLine, parseCsv, parseMoney } from "@outlay/policy";

export interface ClaimFile {
  payload: ClaimPayload;
  /** Receipt file paths by 1-based line number, relative to the claim file. */
  receipts: Map<number, string>;
  errors: string[];
}

const REQUIRED = ["date", "category", "description", "amount", "currency"];

/**
 * Reads a claim from CSV with the columns date, category, description, amount, currency and an optional
 * receipt (a file path). The claim's title is the file name without its extension.
 */
export const readClaimFile = (path: string, text: string): ClaimFile => {
  const rows = parseCsv(text);
  const errors: string[] = [];
  const receipts = new Map<number, string>();
  const lines: ExpenseLine[] = [];

  const missing = REQUIRED.filter((column) => rows.length > 0 && !(column in (rows[0] ?? {})));
  if (rows.length === 0 || missing.length > 0) {
    return {
      payload: { title: "", lines: [] },
      receipts,
      errors: [rows.length === 0 ? "The file has no expense lines" : `Missing columns: ${missing.join(", ")}`],
    };
  }

  for (const [index, row] of rows.entries()) {
    const number = index + 1;
    const currency = (row.currency ?? "").toUpperCase();
    const category = (row.category ?? "").toLowerCase() as Category;
    if (!CATEGORIES.includes(category)) {
      errors.push(`Line ${number}: category must be one of ${CATEGORIES.join(", ")}`);
      continue;
    }
    let amountMinor: number;
    try {
      amountMinor = parseMoney(row.amount ?? "", currency);
    } catch (error) {
      errors.push(`Line ${number}: ${(error as Error).message}`);
      continue;
    }
    lines.push({ date: row.date ?? "", category, description: row.description ?? "", amountMinor, currency });
    if (row.receipt) {
      receipts.set(number, row.receipt);
    }
  }

  return { payload: { title: basename(path, extname(path)), lines }, receipts, errors };
};
