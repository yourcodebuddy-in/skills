import assert from "node:assert/strict";
import test from "node:test";
import { splitAwardTranches, splitWeightedTranches } from "../src/index.ts";

test("splits equal tranches preserving exact integer cents", () => {
  const schedule = splitAwardTranches(100_001, 3, [
    "2026-07-01",
    "2026-10-01",
    "2027-01-01",
  ]);
  assert.equal(schedule.length, 3);
  assert.deepEqual(
    schedule.map((item) => item.amountCents),
    [33_334, 33_334, 33_333],
  );
  const sum = schedule.reduce((acc, item) => acc + item.amountCents, 0);
  assert.equal(sum, 100_001);
});

test("allocates multi-tranche award totals across three schedule dates", () => {
  const tranches = splitAwardTranches(100_001, 3, [
    "2026-07-01",
    "2026-10-01",
    "2027-01-01",
  ]);
  assert.equal(tranches.length, 3);
  assert.deepEqual(
    tranches.map((tranche) => tranche.amountCents),
    [33_334, 33_334, 33_333],
  );
  const total = tranches.reduce((acc, tranche) => acc + tranche.amountCents, 0);
  assert.equal(total, 100_001);
});

test("splits weighted tranches using basis points", () => {
  const tranches = splitWeightedTranches(
    1_000_003,
    [5000, 3000, 2000],
    ["2026-07-01", "2026-11-01", "2027-03-01"],
  );
  assert.deepEqual(
    tranches.map((t) => t.amountCents),
    [500_002, 300_001, 200_000],
  );
  assert.equal(
    tranches.reduce((acc, t) => acc + t.amountCents, 0),
    1_000_003,
  );
});
