import assert from "node:assert/strict";
import { test } from "node:test";
import { amountCents, formatCents } from "./money.ts";

test("prices minutes at an hourly rate", () => {
  assert.equal(amountCents(60, 12_000), 12_000);
  assert.equal(amountCents(90, 12_000), 18_000);
  assert.equal(amountCents(15, 9_500), 2_375);
});

test("rounds to the nearest cent", () => {
  assert.equal(amountCents(10, 100), 17);
  assert.equal(amountCents(20, 100), 33);
});

test("formats cents as currency", () => {
  assert.equal(formatCents(123_456), "$1,234.56");
  assert.equal(formatCents(5), "$0.05");
  assert.equal(formatCents(1_000, "EUR", "de-DE"), "10,00 €");
});
