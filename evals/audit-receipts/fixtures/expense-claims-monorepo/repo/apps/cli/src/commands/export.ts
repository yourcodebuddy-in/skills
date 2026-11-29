import { isIsoDate, monthBounds } from "@outlay/policy";
import type { ApiClient } from "../api-client.ts";
import type { Io } from "../io.ts";

export interface ExportOptions {
  month?: string;
  from?: string;
  to?: string;
  format?: string;
  out?: string;
}

/** Downloads approved and paid claim lines for a month (default: this month) or a date range. */
export const exportClaims = async (client: ApiClient, io: Io, options: ExportOptions): Promise<number> => {
  const format = options.format ?? "csv";
  if (format !== "csv" && format !== "json") {
    io.err("--format must be csv or json");
    return 2;
  }
  let range: { from: string; to: string };
  if (options.from || options.to) {
    if (!(isIsoDate(options.from) && isIsoDate(options.to))) {
      io.err("--from and --to must both be dates (YYYY-MM-DD)");
      return 2;
    }
    range = { from: options.from, to: options.to };
  } else {
    try {
      range = monthBounds(options.month ?? io.now().toISOString().slice(0, 7));
    } catch (error) {
      io.err((error as Error).message);
      return 2;
    }
  }
  const text = await client.exportClaims(range.from, range.to, format);
  if (options.out) {
    await io.writeText(options.out, text);
    io.err(`Wrote ${options.out} (${range.from} to ${range.to})`);
  } else {
    io.out(text.trimEnd());
  }
  return 0;
};
