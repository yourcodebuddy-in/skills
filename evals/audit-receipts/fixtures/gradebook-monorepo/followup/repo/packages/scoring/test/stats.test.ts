import assert from "node:assert/strict";
import { test } from "node:test";
import { classStats, mean, median } from "../src/stats.ts";

test("mean and median of nothing are null", () => {
  assert.equal(mean([]), null);
  assert.equal(median([]), null);
});

test("median of an odd count is the middle value", () => {
  assert.equal(median([70, 90, 80]), 80);
});

test("median of an even count is the mean of the middle two", () => {
  assert.equal(median([60, 90, 70, 80]), 75);
});

test("median orders values as numbers", () => {
  assert.equal(median([100, 85, 92]), 92);
  assert.equal(median([9.5, 10, 100, 40]), 25);
});

test("class stats", () => {
  assert.deepEqual(classStats([72, 85, 64, 91]), { count: 4, mean: 78, median: 78.5, high: 91, low: 64 });
});
