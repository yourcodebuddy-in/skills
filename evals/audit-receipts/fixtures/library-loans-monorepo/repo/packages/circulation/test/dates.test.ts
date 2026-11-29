import assert from "node:assert/strict";
import { test } from "node:test";

import { addDays, daysBetween, isCalendarDate, localDate, weekday } from "../src/dates.ts";

test("localDate gives the date in the library's time zone", () => {
  const evening = new Date("2026-03-11T02:30:00Z");
  assert.equal(localDate(evening, "America/Chicago"), "2026-03-10");
  assert.equal(localDate(evening, "UTC"), "2026-03-11");
});

test("addDays crosses month and year ends", () => {
  assert.equal(addDays("2026-01-31", 1), "2026-02-01");
  assert.equal(addDays("2026-12-31", 1), "2027-01-01");
  assert.equal(addDays("2026-03-01", -1), "2026-02-28");
});

test("addDays is not moved by daylight saving changes", () => {
  assert.equal(addDays("2026-03-07", 2), "2026-03-09");
  assert.equal(addDays("2026-10-31", 2), "2026-11-02");
});

test("daysBetween counts whole days", () => {
  assert.equal(daysBetween("2026-03-10", "2026-03-13"), 3);
  assert.equal(daysBetween("2026-03-13", "2026-03-10"), -3);
});

test("weekday numbers Sunday as 0", () => {
  assert.equal(weekday("2026-03-08"), 0);
  assert.equal(weekday("2026-03-14"), 6);
});

test("isCalendarDate accepts only real YYYY-MM-DD dates", () => {
  assert.equal(isCalendarDate("2026-03-10"), true);
  assert.equal(isCalendarDate("2026-3-10"), false);
  assert.equal(isCalendarDate("10/03/2026"), false);
  assert.throws(() => addDays("March 10", 1), /YYYY-MM-DD/);
});
