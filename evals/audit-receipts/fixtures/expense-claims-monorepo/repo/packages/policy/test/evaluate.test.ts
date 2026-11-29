import assert from "node:assert/strict";
import { test } from "node:test";
import { resolvePolicy } from "../src/defaults.ts";
import { evaluateClaim } from "../src/evaluate.ts";
import type { ExpenseLine } from "../src/types.ts";

const now = new Date("2026-03-20T12:00:00Z");
const policy = resolvePolicy({ currency: "EUR", timeZone: "Europe/Berlin" });

const line = (overrides: Partial<ExpenseLine> = {}): ExpenseLine => ({
  date: "2026-03-10",
  category: "travel",
  description: "Train",
  amountMinor: 1800,
  currency: "EUR",
  receiptId: null,
  ...overrides,
});

test("accepts a claim within policy", () => {
  const result = evaluateClaim([line(), line({ category: "meals", amountMinor: 2200 })], policy, { now });
  assert.equal(result.ok, true);
  assert.equal(result.totalMinor, 4000);
  assert.equal(result.approvalsRequired, 1);
});

test("flags a missing receipt over the threshold", () => {
  const result = evaluateClaim([line({ amountMinor: 2501 })], policy, { now });
  assert.deepEqual(
    result.flags.map((flag) => flag.code),
    ["receipt_missing"],
  );
  assert.equal(evaluateClaim([line({ amountMinor: 2501, receiptId: 7 })], policy, { now }).ok, true);
});

test("flags dates that are invalid, in the future or too old", () => {
  const result = evaluateClaim(
    [line({ date: "2026-02-30" }), line({ date: "2026-03-21" }), line({ date: "2025-12-01" })],
    policy,
    { now },
  );
  assert.deepEqual(
    result.flags.map((flag) => [flag.line, flag.code]),
    [
      [1, "invalid_date"],
      [2, "future_date"],
      [3, "too_old"],
    ],
  );
});

test("flags lines over the daily meal limit", () => {
  const result = evaluateClaim([line({ category: "meals", amountMinor: 8000 })], policy, { now });
  assert.equal(result.ok, false);
  assert.ok(result.flags.length > 0);
});

test("adds up lines in the same category on the same day", () => {
  const lines = [
    line({ category: "lodging", amountMinor: 15_000, receiptId: 1 }),
    line({ category: "lodging", amountMinor: 12_000, receiptId: 2 }),
    line({ category: "lodging", amountMinor: 12_000, receiptId: 3, date: "2026-03-11" }),
  ];
  const flagged = evaluateClaim(lines, policy, { now }).flags.filter((flag) => flag.code === "over_daily_limit");
  assert.deepEqual(
    flagged.map((flag) => flag.line),
    [1, 2],
  );
});

test("converts other currencies with the rate for the line's date", () => {
  const ratesFor = (date: string) => (date === "2026-03-10" ? { base: "EUR", rates: { USD: 1.25 } } : undefined);
  const result = evaluateClaim([line({ currency: "USD", amountMinor: 2000 })], policy, { now, ratesFor });
  assert.equal(result.totalMinor, 1600);
  assert.equal(result.lines[0]?.rate, 0.8);

  const missing = evaluateClaim([line({ currency: "USD", date: "2026-03-09" })], policy, { now, ratesFor });
  assert.deepEqual(
    missing.flags.map((flag) => flag.code),
    ["no_rate"],
  );
});

test("requires a second approval from the policy's limit", () => {
  const strict = resolvePolicy({ secondApprovalFromMinor: 50_000 });
  const big = [line({ category: "equipment", amountMinor: 50_000, receiptId: 4 })];
  assert.equal(evaluateClaim(big, strict, { now }).approvalsRequired, 2);
  assert.equal(evaluateClaim([line({ amountMinor: 49_999, receiptId: 4 })], strict, { now }).approvalsRequired, 1);
});
