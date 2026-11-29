// CSV as spreadsheet apps write it: comma separated, fields quoted with double quotes when needed,
// quotes doubled inside quoted fields. Fields can't contain line breaks.

const LINE_BREAK = /\r?\n/;
const NEEDS_QUOTES = /[",\r\n]/;

/** Removes the surrounding quotes from a field and undoubles quotes inside it. */
export const unquote = (field: string): string =>
  field.length >= 2 && field.startsWith('"') && field.endsWith('"') ? field.slice(1, -1).replaceAll('""', '"') : field;

/** Splits one CSV line into its fields. */
export const splitCsvLine = (line: string): string[] => {
  const fields: string[] = [];
  let current = "";
  let quoted = false;
  for (const char of line) {
    if (char === '"') {
      quoted = !quoted;
      current += char;
    } else if (char === "," && !quoted) {
      fields.push(unquote(current));
      current = "";
    } else {
      current += char;
    }
  }
  fields.push(unquote(current));
  return fields;
};

export const escapeCsvField = (value: string | number | null | undefined): string => {
  const text = value === null || value === undefined ? "" : String(value);
  return NEEDS_QUOTES.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
};

/** Reads CSV with a header row into one record per row, keyed by the header names. Skips blank lines. */
export const parseCsv = (text: string): Record<string, string>[] => {
  const [headerLine, ...rows] = text.replace(/^﻿/, "").split(LINE_BREAK);
  if (!headerLine) {
    return [];
  }
  const header = splitCsvLine(headerLine).map((name) => name.trim().toLowerCase());
  return rows
    .filter((row) => row.trim() !== "")
    .map((row) => {
      const fields = splitCsvLine(row);
      return Object.fromEntries(header.map((name, index) => [name, (fields[index] ?? "").trim()]));
    });
};

/** Writes a header row and rows as CSV, ending with a line break. */
export const toCsv = (header: readonly string[], rows: readonly (readonly (string | number | null)[])[]): string =>
  [header, ...rows].map((row) => row.map(escapeCsvField).join(",")).join("\n").concat("\n");
