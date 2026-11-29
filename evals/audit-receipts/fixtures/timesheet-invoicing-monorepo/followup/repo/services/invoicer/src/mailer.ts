import { formatCents } from "@quarterhour/timecalc";
import type { CreatedInvoice } from "./accounting.ts";
import type { InvoicerConfig } from "./config.ts";
import type { Invoice } from "./invoices.ts";
import { periodLabel } from "./period.ts";

export const invoiceEmailText = (invoice: Invoice, created: CreatedInvoice): string =>
  [
    `Hello ${invoice.clientName},`,
    "",
    `Invoice ${created.number} for ${periodLabel(invoice.period)} comes to ${formatCents(invoice.totalCents)}.`,
    `You can see it and pay it here: ${created.url}`,
    "",
    "Thank you.",
  ].join("\n");

export const sendInvoiceEmail = async (config: InvoicerConfig, invoice: Invoice, created: CreatedInvoice): Promise<void> => {
  const url = new URL("/v1/messages", config.mailUrl);
  const headers = {
    authorization: `Bearer ${config.mailKey}`,
    "content-type": "application/json",
  };
  const response = await fetch(url, {
    method: "POST",
    headers,
    body: JSON.stringify({
      from: config.mailFrom,
      to: invoice.clientEmail,
      subject: `Invoice ${created.number} for ${periodLabel(invoice.period)}`,
      text: invoiceEmailText(invoice, created),
    }),
    signal: AbortSignal.timeout(config.requestTimeoutMs),
  });
  if (!response.ok) {
    const request = JSON.stringify({ method: "POST", url: url.href, headers, to: invoice.clientEmail });
    throw new Error(`mail API answered ${response.status} to ${request}: ${await response.text()}`);
  }
};
