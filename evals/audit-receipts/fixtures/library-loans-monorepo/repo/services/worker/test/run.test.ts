import assert from "node:assert/strict";
import { test } from "node:test";

import { runNightly } from "../src/run.ts";
import { NIGHTLY } from "../src/schedule.ts";
import { context, fakeGateway, queue, testDatabase } from "./helpers.ts";

test("every scheduled job loads and runs on an empty night", async () => {
  const results = await runNightly(context(testDatabase()));
  assert.deepEqual(
    results.map((result) => [result.name, result.ok]),
    NIGHTLY.map((name) => [name, true]),
  );
});

test("a job that fails is tried again", async () => {
  const db = testDatabase();
  queue(db, 1, "hold-ready", { holdId: 1, title: "The Overstory", branch: "Main", pickupBy: "2026-03-17" });
  const { gateway, sent } = fakeGateway(1);
  const [result] = await runNightly(context(db, { gateway }), ["send-notices"]);
  assert.deepEqual(result, { name: "send-notices", ok: true, attempts: 2 });
  assert.equal(sent.length, 1);
});

test("a job that keeps failing is reported, and the rest still run", async () => {
  const db = testDatabase();
  queue(db, 1, "hold-ready", { holdId: 1, title: "The Overstory", branch: "Main", pickupBy: "2026-03-17" });
  const { gateway } = fakeGateway(5);
  const results = await runNightly(context(db, { gateway }), ["send-notices", "expire-holds"]);
  assert.deepEqual(
    results.map((result) => [result.name, result.ok, result.attempts]),
    [
      ["send-notices", false, 2],
      ["expire-holds", true, 1],
    ],
  );
});
