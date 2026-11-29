import assert from "node:assert/strict";
import { test } from "node:test";
import { longDate, plural, scoreRange } from "../src/format.ts";

test("score range", () => {
  assert.equal(scoreRange([]), "");
  assert.equal(scoreRange([88]), "88%");
  assert.equal(scoreRange([72, 95, 81]), "72%–95%");
  assert.equal(scoreRange([66.6, 66.7]), "67%");
});

test("score range runs from the lowest score to the highest", () => {
  assert.equal(scoreRange([95, 72, 88]), "72%–95%");
  assert.equal(scoreRange([81, 64]), "64%–81%");
});

test("plural", () => {
  assert.equal(plural(1, "grade"), "1 grade");
  assert.equal(plural(3, "grade"), "3 grades");
});

test("long date", () => {
  assert.equal(longDate("2026-03-10"), "Tuesday 10 March");
});
