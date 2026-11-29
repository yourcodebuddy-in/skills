const NEEDS_QUOTES = /[",\r\n]/;

const cell = (value: string | number | null): string => {
  const text = value === null ? "" : String(value);
  return NEEDS_QUOTES.test(text) ? `"${text.replaceAll('"', '""')}"` : text;
};

/** Rows of cells as CSV text, with a header row first. */
export const toCsv = (header: readonly string[], rows: readonly (readonly (string | number | null)[])[]): string =>
  [header, ...rows].map((row) => row.map(cell).join(",")).join("\r\n");
