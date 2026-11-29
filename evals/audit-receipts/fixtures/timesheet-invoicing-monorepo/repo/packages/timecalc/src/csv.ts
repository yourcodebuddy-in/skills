export type Cell = string | number | boolean | null;

const NEEDS_QUOTES = /[",\r\n]/;
const STARTS_LIKE_FORMULA = /^[=+\-@\t\r]/;

/** One CSV cell. Text that a spreadsheet would run as a formula gets a leading quote. */
export const csvCell = (value: Cell): string => {
  if (value === null) {
    return "";
  }
  let text = String(value);
  if (typeof value === "string" && STARTS_LIKE_FORMULA.test(text)) {
    text = `'${text}`;
  }
  return NEEDS_QUOTES.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
};

export const toCsv = (header: string[], rows: Cell[][]): string =>
  [header, ...rows].map((row) => row.map(csvCell).join(",")).join("\r\n") + "\r\n";
