import assert from "node:assert/strict";
import { test } from "node:test";

import { isOpen, nextOpenDay, openDaysBetween } from "../src/calendar.ts";
import { dueDate } from "../src/policy.ts";
import { aCalendar } from "../src/testing.ts";

test("a branch is closed on its closed weekdays and closures", () => {
  const calendar = aCalendar({ closures: ["2026-07-04"] });
  assert.equal(isOpen("2026-03-08", calendar), false);
  assert.equal(isOpen("2026-03-09", calendar), true);
  assert.equal(isOpen("2026-07-04", calendar), false);
});

test("nextOpenDay skips a Sunday and a holiday Monday", () => {
  const calendar = aCalendar({ closures: ["2026-05-25"] });
  assert.equal(nextOpenDay("2026-05-24", calendar), "2026-05-26");
  assert.equal(nextOpenDay("2026-05-26", calendar), "2026-05-26");
});

test("openDaysBetween leaves out the first day and closed days", () => {
  assert.equal(openDaysBetween("2026-03-06", "2026-03-09", aCalendar()), 2);
  assert.equal(openDaysBetween("2026-03-09", "2026-03-09", aCalendar()), 0);
});

test("a due date that falls on a closed day moves to the next open day", () => {
  assert.equal(dueDate("2026-02-15", "book", aCalendar()), "2026-03-09");
  assert.equal(dueDate("2026-03-02", "dvd", aCalendar()), "2026-03-09");
  assert.equal(dueDate("2026-03-03", "dvd", aCalendar()), "2026-03-10");
});
