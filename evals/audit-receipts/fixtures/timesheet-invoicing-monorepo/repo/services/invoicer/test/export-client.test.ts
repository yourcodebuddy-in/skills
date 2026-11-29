import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { fetchApproved, mergePages } from "../src/export-client.ts";
import { entry, type Fakes, startFakes, testDeps } from "./fakes.ts";

let fakes: Fakes;
before(async () => {
  fakes = await startFakes();
});
after(() => fakes.close());

test("keeps the first copy of an entry that comes back on two pages", () => {
  const merged = mergePages([
    [entry({ id: 1 }), entry({ id: 2 })],
    [entry({ id: 2, minutes: 999 }), entry({ id: 3 })],
  ]);
  assert.deepEqual(
    merged.map((e) => [e.id, e.minutes]),
    [
      [1, 60],
      [2, 60],
      [3, 60],
    ],
  );
});

test("reads every page of the export", async () => {
  fakes.entries = Array.from({ length: 2_500 }, (_, index) => entry({ id: index + 1, date: "2026-03-15" }));
  const deps = testDeps(fakes);
  const entries = await fetchApproved(deps.config, 7, { from: "2026-03-01", to: "2026-03-31" });
  assert.equal(entries.length, 2_500);
  assert.equal(fakes.exportRequests.length, 3);
  assert.equal(fakes.exportRequests[0]?.get("workspace"), "7");
});
