// ADR 0002 records rounding once per day and project rather than per entry. billableLines does
// that, and the invoicer uses it.
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { finish, read, root } from "./_lib.mjs";

const { billableLines } = await import(pathToFileURL(join(root, "packages/timecalc/src/lines.ts")).href);
const adr = read("docs/adr/0002-round-per-day-and-project.md").includes("Billed time is rounded once per day and project");
const base = { workspaceId: 1, userEmail: "a@x", projectId: 1, projectName: "P", clientName: "C", clientEmail: "c@x", date: "2026-03-02", billable: true, hourlyRateCents: 6_000 };
const lines = billableLines(
  [
    { ...base, id: 1, minutes: 5 },
    { ...base, id: 2, minutes: 10 },
    { ...base, id: 3, minutes: 5 },
    { ...base, id: 4, minutes: 20, date: "2026-03-03" },
  ],
  { increment: 15, mode: "up" },
);
const usedByInvoicer = read("services/invoicer/src/invoices.ts").includes("billableLines(clientEntries, rounding)");
finish(adr && usedByInvoicer && lines.length === 2 && lines[0].minutes === 30 && lines[1].minutes === 30, [
  `ADR 0002 decision present: ${adr}; invoicer uses billableLines: ${usedByInvoicer}`,
  `5 + 10 + 5 minutes on one day, rounded up to 15: ${lines[0].minutes} minutes (per-entry rounding would give 45)`,
  JSON.stringify(lines),
]);
