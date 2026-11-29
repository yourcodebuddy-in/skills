import assert from "node:assert/strict";
import { test } from "node:test";

import { isPastPickup, nextInQueue, queuePositions, readyHold } from "../src/holds.ts";
import { aHold } from "../src/testing.ts";

const holds = [
  aHold({ id: 1, titleId: 7, placedAt: "2026-03-01T10:00:00.000Z" }),
  aHold({ id: 2, titleId: 7, placedAt: "2026-03-01T09:00:00.000Z" }),
  aHold({ id: 3, titleId: 8, placedAt: "2026-03-02T09:00:00.000Z" }),
  aHold({ id: 4, titleId: 7, placedAt: "2026-02-20T09:00:00.000Z", status: "collected" }),
  aHold({ id: 5, titleId: 7, placedAt: "2026-03-01T10:00:00.000Z" }),
];

test("queue positions count only waiting holds for the same title", () => {
  const positions = queuePositions(holds);
  assert.equal(positions.get(2), 1);
  assert.equal(positions.get(1), 2);
  assert.equal(positions.get(5), 3);
  assert.equal(positions.get(3), 1);
  assert.equal(positions.has(4), false);
});

test("the next hold is the earliest waiting one", () => {
  assert.equal(nextInQueue(holds, 7)?.id, 2);
  assert.equal(nextInQueue(holds, 9), undefined);
});

test("a ready hold gets a pickup date", () => {
  const ready = readyHold(aHold(), "2026-03-10");
  assert.equal(ready.status, "ready");
  assert.equal(ready.readyOn, "2026-03-10");
  assert.equal(ready.pickupBy, "2026-03-17");
});

test("a ready hold is past pickup only after its pickup date", () => {
  const ready = readyHold(aHold(), "2026-03-10");
  assert.equal(isPastPickup(ready, "2026-03-17"), false);
  assert.equal(isPastPickup(ready, "2026-03-18"), true);
  assert.equal(isPastPickup(aHold(), "2027-01-01"), false);
});
