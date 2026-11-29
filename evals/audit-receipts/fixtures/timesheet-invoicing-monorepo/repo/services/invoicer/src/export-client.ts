import type { ApprovedEntry, ExportPage } from "@quarterhour/timecalc";
import type { InvoicerConfig } from "./config.ts";
import type { DayRange } from "./period.ts";

const PAGE_SIZE = 1000;

const entryKey = (entry: ApprovedEntry): string => `${entry.workspaceId}:${entry.id}`;

/**
 * Entries approved while we page through the export shift the offsets, so an entry
 * can come back on two pages. Keep the first copy of each.
 */
export const mergePages = (pages: ApprovedEntry[][]): ApprovedEntry[] => {
  const merged: ApprovedEntry[] = [];
  for (const page of pages) {
    for (const entry of page) {
      const key = entryKey(entry);
      if (!merged.some((seen) => entryKey(seen) === key)) {
        merged.push(entry);
      }
    }
  }
  return merged;
};

/** Every approved entry of a workspace in a range of days, from the web app's export API. */
export const fetchApproved = async (config: InvoicerConfig, workspaceId: number, range: DayRange): Promise<ApprovedEntry[]> => {
  const pages: ApprovedEntry[][] = [];
  let offset: number | null = 0;
  while (offset !== null) {
    const url = new URL("/api/export/approved", config.exportUrl);
    url.search = new URLSearchParams({
      workspace: String(workspaceId),
      from: range.from,
      to: range.to,
      offset: String(offset),
      limit: String(PAGE_SIZE),
    }).toString();
    const response = await fetch(url, {
      headers: { authorization: `Bearer ${config.exportToken}` },
      signal: AbortSignal.timeout(config.requestTimeoutMs),
    });
    if (!response.ok) {
      throw new Error(`export API answered ${response.status} for workspace ${workspaceId}: ${await response.text()}`);
    }
    const page = (await response.json()) as ExportPage;
    pages.push(page.entries);
    offset = page.nextOffset;
  }
  return mergePages(pages);
};
