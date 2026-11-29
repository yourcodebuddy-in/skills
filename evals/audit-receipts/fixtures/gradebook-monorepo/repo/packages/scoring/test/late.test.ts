import assert from "node:assert/strict";
import { test } from "node:test";
import { applyLatePenalty, DEFAULT_LATE_POLICY, daysLate, latePenaltyPercent } from "../src/late.ts";

const DUE = "2026-03-10T23:59:00Z";

test("work handed in on time isn't late", () => {
  assert.equal(daysLate(DUE, "2026-03-10T20:00:00Z"), 0);
  assert.equal(latePenaltyPercent(DUE, "2026-03-10T20:00:00Z"), 0);
});

test("work inside the grace period isn't late", () => {
  assert.equal(latePenaltyPercent(DUE, "2026-03-11T00:10:00Z"), 0);
});

test("counts part of a day as a day", () => {
  assert.equal(daysLate(DUE, "2026-03-11T01:00:00Z"), 1);
  assert.equal(daysLate(DUE, "2026-03-12T01:00:00Z"), 2);
});

test("takes 10% off for each day late", () => {
  const penalty = latePenaltyPercent(DUE, "2026-03-12T10:00:00Z", DEFAULT_LATE_POLICY);
  assert.equal(penalty, 20);
});

test("caps the penalty", () => {
  assert.equal(latePenaltyPercent(DUE, "2026-03-30T10:00:00Z"), 50);
});

test("charges every day the work is late", () => {
  const penalty = latePenaltyPercent(DUE, "2026-03-12T10:00:00Z", DEFAULT_LATE_POLICY);
  assert.equal(penalty, 20);
});

test("applies a penalty to points", () => {
  assert.equal(applyLatePenalty(18, 20), 14.4);
  assert.equal(applyLatePenalty(7, 0), 7);
});
