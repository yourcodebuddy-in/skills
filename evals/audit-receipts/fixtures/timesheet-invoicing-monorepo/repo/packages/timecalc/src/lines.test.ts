import assert from "node:assert/strict";
import { test } from "node:test";
import { billableLines, totalCents } from "./lines.ts";
import type { ApprovedEntry } from "./types.ts";

const entry = (overrides: Partial<ApprovedEntry>): ApprovedEntry => ({
  id: 1,
  workspaceId: 1,
  userEmail: "ana@example.com",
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

test("adds up a day's minutes per project before rounding", () => {
  const lines = billableLines(
    [entry({ id: 1, minutes: 5 }), entry({ id: 2, minutes: 5 }), entry({ id: 3, minutes: 5 })],
    { increment: 15, mode: "up" },
  );
  assert.equal(lines.length, 1);
  assert.equal(lines[0]?.minutes, 15);
  assert.equal(lines[0]?.amountCents, 3_000);
});

test("keeps days and projects apart", () => {
  const lines = billableLines(
    [
      entry({ id: 1, date: "2026-03-10", projectId: 11, projectName: "App" }),
      entry({ id: 2, date: "2026-03-09" }),
      entry({ id: 3, date: "2026-03-10" }),
    ],
    { increment: 15, mode: "nearest" },
  );
  assert.deepEqual(
    lines.map((line) => [line.date, line.projectId]),
    [
      ["2026-03-09", 10],
      ["2026-03-10", 10],
      ["2026-03-10", 11],
    ],
  );
  assert.equal(totalCents(lines), 36_000);
});

test("leaves out time that isn't billable", () => {
  const lines = billableLines([entry({ billable: false }), entry({ id: 2, minutes: 30 })], { mode: "nearest" });
  assert.equal(totalCents(lines), 6_000);
});
