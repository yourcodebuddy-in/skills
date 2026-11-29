import { type ApprovedEntry, billableLines, type InvoiceLine, type RoundingOptions, totalCents } from "@quarterhour/timecalc";

export interface Invoice {
  workspaceId: number;
  period: string;
  clientName: string;
  clientEmail: string;
  lines: InvoiceLine[];
  totalCents: number;
}

/** One invoice per client for a period. Clients with nothing billable get none. */
export const buildInvoices = (
  workspaceId: number,
  period: string,
  entries: ApprovedEntry[],
  rounding: RoundingOptions,
): Invoice[] => {
  const byClient = new Map<string, ApprovedEntry[]>();
  for (const entry of entries) {
    const list = byClient.get(entry.clientEmail) ?? [];
    list.push(entry);
    byClient.set(entry.clientEmail, list);
  }
  const invoices: Invoice[] = [];
  for (const [clientEmail, clientEntries] of byClient) {
    const lines = billableLines(clientEntries, rounding);
    const total = totalCents(lines);
    if (total === 0) {
      continue;
    }
    invoices.push({
      workspaceId,
      period,
      clientName: clientEntries[0]?.clientName ?? clientEmail,
      clientEmail,
      lines,
      totalCents: total,
    });
  }
  return invoices.sort((a, b) => a.clientName.localeCompare(b.clientName));
};
