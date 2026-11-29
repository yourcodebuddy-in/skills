import assert from "node:assert/strict";
import { test } from "node:test";

import { ALWAYS_OPEN } from "../src/calendar.ts";
import { lostItemCharge, overdueFine, parseCents } from "../src/fines.ts";
import { LOAN_RULES } from "../src/policy.ts";
import { aCalendar } from "../src/testing.ts";

test("no fine when an item comes back on or before its due date", () => {
  assert.equal(overdueFine("2026-03-10", "2026-03-10", "book", ALWAYS_OPEN), 0);
  assert.equal(overdueFine("2026-03-10", "2026-03-02", "dvd", ALWAYS_OPEN), 0);
});

test("charges the daily rate for each day late", () => {
  assert.equal(overdueFine("2026-03-10", "2026-03-13", "book", ALWAYS_OPEN), 75);
});

test("days the branch is closed are not charged", () => {
  assert.equal(overdueFine("2026-03-07", "2026-03-09", "dvd", aCalendar()), 100);
});

test("a fine stops at the material's cap", () => {
  assert.equal(overdueFine("2026-03-10", "2026-06-10", "dvd", ALWAYS_OPEN), LOAN_RULES.dvd.maxFineCents);
});

test("charges 25 cents a day for a late book", () => {
  assert.equal(overdueFine("2026-03-10", "2026-03-13", "book", ALWAYS_OPEN), 75);
});

test("a lost item costs its replacement plus processing", () => {
  assert.equal(lostItemCharge(1899), 2399);
  assert.throws(() => lostItemCharge(null), /replacement cost/);
});

test("parseCents reads amounts as staff type them", () => {
  assert.equal(parseCents("4.10"), 410);
  assert.equal(parseCents("$12"), 1200);
  assert.equal(parseCents("0.5"), 50);
  assert.equal(parseCents(" 3.07 "), 307);
  assert.throws(() => parseCents("4,10"), /not an amount/);
});
