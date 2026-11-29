import assert from "node:assert/strict";
import { test } from "node:test";
import { defaultPolicy, resolvePolicy } from "../src/defaults.ts";

test("keeps defaults the company doesn't set", () => {
  const policy = resolvePolicy({ currency: "SEK", maxAgeDays: 60 });
  assert.equal(policy.currency, "SEK");
  assert.equal(policy.maxAgeDays, 60);
  assert.equal(policy.receiptRequiredOverMinor, defaultPolicy.receiptRequiredOverMinor);
});

test("merges daily limits per category", () => {
  const policy = resolvePolicy({ dailyLimitsMinor: { meals: 4500 } });
  assert.deepEqual(policy.dailyLimitsMinor, { meals: 4500, lodging: 25_000 });
});

test("doesn't change the defaults", () => {
  resolvePolicy({ dailyLimitsMinor: { travel: 1 } });
  assert.equal(defaultPolicy.dailyLimitsMinor.travel, undefined);
  assert.equal(Object.isFrozen(defaultPolicy), true);
});
