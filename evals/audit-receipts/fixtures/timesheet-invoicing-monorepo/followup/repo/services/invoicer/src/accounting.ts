import { formatDuration } from "@quarterhour/timecalc";
import type { InvoicerConfig } from "./config.ts";
import type { Invoice } from "./invoices.ts";
import { periodLabel } from "./period.ts";

export interface CreatedInvoice {
  id: string;
  number: string;
  url: string;
}

/** Creates the invoice in the accounting system, which numbers it and hosts the payment page. */
export const createInvoice = async (config: InvoicerConfig, invoice: Invoice): Promise<CreatedInvoice> => {
  const response = await fetch(new URL("/v1/invoices", config.accountingUrl), {
    method: "POST",
    headers: {
      authorization: `Bearer ${config.accountingKey}`,
      "content-type": "application/json",
    },
    body: JSON.stringify({
      customer: { name: invoice.clientName, email: invoice.clientEmail },
      currency: "USD",
      memo: `Time for ${periodLabel(invoice.period)}`,
      lines: invoice.lines.map((line) => ({
        description: `${line.date} · ${line.projectName} · ${formatDuration(line.minutes)}`,
        amountCents: line.amountCents,
      })),
    }),
    signal: AbortSignal.timeout(config.requestTimeoutMs),
  });
  if (!response.ok) {
    throw new Error(`accounting API answered ${response.status}: ${await response.text()}`);
  }
  return (await response.json()) as CreatedInvoice;
};
