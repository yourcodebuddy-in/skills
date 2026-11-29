import assert from "node:assert/strict";
import { test } from "node:test";
import { addDays, isValidDay, startOfWeek, weekDays } from "./week.ts";

test("finds the Monday of a week", () => {
  assert.equal(startOfWeek("2026-03-09"), "2026-03-09");
  assert.equal(startOfWeek("2026-03-11"), "2026-03-09");
  assert.equal(startOfWeek("2026-03-14"), "2026-03-09");
});

test("weeks cross month and year ends", () => {
  assert.equal(startOfWeek("2026-04-02"), "2026-03-30");
  assert.equal(startOfWeek("2027-01-01"), "2026-12-28");
});

test("lists the days of a week", () => {
  assert.deepEqual(weekDays("2026-03-09"), [
    "2026-03-09",
    "2026-03-10",
    "2026-03-11",
    "2026-03-12",
    "2026-03-13",
    "2026-03-14",
    "2026-03-15",
  ]);
});

test("checks days", () => {
  assert.equal(isValidDay("2026-02-28"), true);
  assert.equal(isValidDay("2026-02-30"), false);
  assert.equal(isValidDay("2026-2-3"), false);
  assert.equal(addDays("2026-02-28", 1), "2026-03-01");
});
