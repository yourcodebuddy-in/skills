import { createServer, type Server } from "node:http";
import type { AddressInfo } from "node:net";
import { mkdtempSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { ApprovedEntry } from "@quarterhour/timecalc";
import type { InvoicerConfig } from "../src/config.ts";
import { openJobs } from "../src/jobs.ts";
import type { Log } from "../src/log.ts";
import type { Deps } from "../src/worker.ts";

export const entry = (overrides: Partial<ApprovedEntry>): ApprovedEntry => ({
  id: 1,
  workspaceId: 7,
  userEmail: "ana@studio.example",
  projectId: 10,
  projectName: "Website",
  clientName: "Northwind",
  clientEmail: "accounts@northwind.example",
  date: "2026-03-09",
  minutes: 60,
  billable: true,
  hourlyRateCents: 12_000,
  ...overrides,
});

export interface Fakes {
  url: string;
  entries: ApprovedEntry[];
  invoices: Array<Record<string, any>>;
  messages: Array<Record<string, any>>;
  exportRequests: URLSearchParams[];
  failMailFor: Set<string>;
  failMailOnce: Set<string>;
  close: () => Promise<void>;
}

/** One local server playing the export API, the accounting API and the mail API. */
export const startFakes = async (): Promise<Fakes> => {
  const fakes = { entries: [], invoices: [], messages: [], exportRequests: [], failMailFor: new Set<string>(), failMailOnce: new Set<string>() } as unknown as Fakes;
  const server: Server = createServer((req, res) => {
    const url = new URL(req.url ?? "/", "http://localhost");
    let body = "";
    req.on("data", (chunk) => {
      body += chunk;
    });
    req.on("end", () => {
      res.setHeader("content-type", "application/json");
      if (url.pathname === "/api/export/approved") {
        fakes.exportRequests.push(url.searchParams);
        const from = url.searchParams.get("from") ?? "";
        const to = url.searchParams.get("to") ?? "";
        const offset = Number(url.searchParams.get("offset"));
        const limit = Number(url.searchParams.get("limit"));
        const inRange = fakes.entries.filter((e) => e.date >= from && e.date <= to);
        const page = inRange.slice(offset, offset + limit);
        res.end(JSON.stringify({ entries: page, nextOffset: offset + limit < inRange.length ? offset + limit : null }));
        return;
      }
      if (url.pathname === "/v1/invoices") {
        const invoice = JSON.parse(body);
        fakes.invoices.push(invoice);
        const number = `INV-${1000 + fakes.invoices.length}`;
        res.end(JSON.stringify({ id: `inv_${fakes.invoices.length}`, number, url: `https://pay.example/${number}` }));
        return;
      }
      if (url.pathname === "/v1/messages") {
        const message = JSON.parse(body);
        if (fakes.failMailFor.has(message.to) || fakes.failMailOnce.delete(message.to)) {
          res.writeHead(503).end(JSON.stringify({ error: "try again later" }));
          return;
        }
        fakes.messages.push(message);
        res.end(JSON.stringify({ id: `msg_${fakes.messages.length}` }));
        return;
      }
      res.writeHead(404).end("{}");
    });
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  fakes.url = `http://127.0.0.1:${(server.address() as AddressInfo).port}`;
  fakes.close = () => new Promise<void>((resolve) => server.close(() => resolve()));
  return fakes;
};

export const quietLog: Log = { info: () => {}, error: () => {} };

export const testDeps = (fakes: Fakes, now = new Date("2026-04-06T06:00:00Z")): Deps => {
  const config: InvoicerConfig = {
    exportUrl: fakes.url,
    exportToken: "export-token",
    accountingUrl: fakes.url,
    accountingKey: "accounting-key",
    mailUrl: fakes.url,
    mailKey: "mail-key",
    mailFrom: "billing@studio.example",
    workspaceIds: [7],
    databasePath: join(mkdtempSync(join(tmpdir(), "invoicer-")), "jobs.db"),
    pollSeconds: 60,
    billingDay: 5,
    requestTimeoutMs: 5_000,
    rounding: { increment: 15, mode: "nearest" },
  };
  return { config, db: openJobs(config.databasePath), log: quietLog, now: () => now };
};
