import { formatMoney, toCsv } from "@outlay/policy";
import type { ExportRow } from "../services/exports.ts";

const HEADER = [
  "claim",
  "employee",
  "email",
  "status",
  "date",
  "category",
  "description",
  "amount",
  "currency",
  "converted",
  "company_currency",
  "rate",
  "paid_at",
];

const NOT_NUMBER = /[^\d.-]/g;

/** "1234.50": the amount without symbol, code or thousands separators, for spreadsheets. */
const plain = (amountMinor: number, currency: string): string => formatMoney(amountMinor, currency).replace(NOT_NUMBER, "");

export const contentType = "text/csv; charset=utf-8";

export const render = (rows: readonly ExportRow[]): string =>
  toCsv(
    HEADER,
    rows.map((row) => [
      row.claim,
      row.employee,
      row.email,
      row.status,
      row.date,
      row.category,
      row.description,
      plain(row.amountMinor, row.currency),
      row.currency,
      plain(row.convertedMinor, row.companyCurrency),
      row.companyCurrency,
      row.rate,
      row.paidAt,
    ]),
  );
