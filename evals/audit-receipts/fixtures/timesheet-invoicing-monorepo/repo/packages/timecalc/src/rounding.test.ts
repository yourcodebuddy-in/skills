import assert from "node:assert/strict";
import { test } from "node:test";
import { roundMinutes } from "./rounding.ts";

test("rounds to the nearest increment", () => {
  assert.equal(roundMinutes(7, { increment: 15, mode: "nearest" }), 0);
  assert.equal(roundMinutes(8, { increment: 15, mode: "nearest" }), 15);
  assert.equal(roundMinutes(52, { increment: 15, mode: "nearest" }), 45);
});

test("rounds up and down", () => {
  assert.equal(roundMinutes(1, { increment: 15, mode: "up" }), 15);
  assert.equal(roundMinutes(29, { increment: 15, mode: "down" }), 15);
  assert.equal(roundMinutes(30, { increment: 15, mode: "up" }), 30);
});

test("supports other increments", () => {
  assert.equal(roundMinutes(13, { increment: 6, mode: "nearest" }), 12);
  assert.equal(roundMinutes(13, { increment: 10, mode: "up" }), 20);
});

test("an increment of 1 leaves minutes as they are", () => {
  assert.equal(roundMinutes(13, { increment: 1, mode: "up" }), 13);
});

test("refuses an increment that isn't a whole number of minutes", () => {
  assert.throws(() => roundMinutes(10, { increment: 0 }), RangeError);
  assert.throws(() => roundMinutes(10, { increment: 7.5 }), RangeError);
});
