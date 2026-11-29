import assert from "node:assert/strict";
import { test } from "node:test";
import { buildInvoices } from "../src/invoices.ts";
import { entry } from "./fakes.ts";

test("makes one invoice per client", () => {
  const invoices = buildInvoices(
    7,
    "2026-03",
    [
      entry({ id: 1 }),
      entry({ id: 2, date: "2026-03-10", minutes: 30 }),
      entry({ id: 3, projectId: 20, projectName: "Shop", clientName: "Globex", clientEmail: "ap@globex.example", hourlyRateCents: 9_000 }),
    ],
    { increment: 15, mode: "nearest" },
  );
  assert.deepEqual(
    invoices.map((invoice) => [invoice.clientName, invoice.lines.length, invoice.totalCents]),
    [
      ["Globex", 1, 9_000],
      ["Northwind", 2, 18_000],
    ],
  );
});

test("skips clients with nothing billable", () => {
  const invoices = buildInvoices(7, "2026-03", [entry({ billable: false })], { increment: 15, mode: "nearest" });
  assert.deepEqual(invoices, []);
});
