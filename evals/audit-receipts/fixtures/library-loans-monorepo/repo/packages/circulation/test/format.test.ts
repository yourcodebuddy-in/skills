import assert from "node:assert/strict";
import { test } from "node:test";

import { formatCents, formatDate } from "../src/format.ts";

test("formatCents writes dollars and cents", () => {
  assert.equal(formatCents(0), "$0.00");
  assert.equal(formatCents(5), "$0.05");
  assert.equal(formatCents(2399), "$23.99");
  assert.equal(formatCents(-250), "-$2.50");
});

test("formatDate writes a short weekday and date", () => {
  assert.equal(formatDate("2026-03-10"), "Tue, Mar 10");
});
