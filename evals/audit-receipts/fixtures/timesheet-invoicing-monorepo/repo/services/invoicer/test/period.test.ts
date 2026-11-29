import assert from "node:assert/strict";
import { test } from "node:test";
import { monthRange, periodLabel, previousPeriod } from "../src/period.ts";

test("gives the first and last day of a month", () => {
  assert.deepEqual(monthRange("2026-03"), { from: "2026-03-01", to: "2026-03-31" });
  assert.deepEqual(monthRange("2026-04"), { from: "2026-04-01", to: "2026-04-30" });
  assert.deepEqual(monthRange("2028-02"), { from: "2028-02-01", to: "2028-02-29" });
});

test("refuses a period that isn't a month", () => {
  assert.throws(() => monthRange("2026-13"), RangeError);
  assert.throws(() => monthRange("March"), RangeError);
});

test("finds last month", () => {
  assert.equal(previousPeriod(new Date("2026-04-02T06:00:00Z")), "2026-03");
  assert.equal(previousPeriod(new Date("2026-01-15T00:00:00Z")), "2025-12");
});

test("names a period", () => {
  assert.equal(periodLabel("2026-03"), "March 2026");
});
