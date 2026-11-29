import assert from "node:assert/strict";
import { test } from "node:test";

import { run } from "../src/jobs/expire-holds.ts";
import { context, testDatabase } from "./helpers.ts";

const withReadyHold = (pickupBy: string) => {
  const db = testDatabase();
  db.exec(`
    UPDATE items SET status = 'on-hold-shelf' WHERE id = 1;
    INSERT INTO holds (id, library_id, title_id, member_id, pickup_branch_id, placed_at, status, item_id, ready_on, pickup_by)
      VALUES (1, 1, 1, 1, 1, '2026-02-20T10:00:00.000Z', 'ready', 1, '2026-03-02', '${pickupBy}');
  `);
  return db;
};

test("a hold is kept through its pickup date", () => {
  const db = withReadyHold("2026-03-10");
  run(context(db));
  assert.deepEqual({ ...db.prepare("SELECT status FROM holds WHERE id = 1").get() }, { status: "ready" });
});

test("an uncollected hold expires and its item goes back on the shelf", () => {
  const db = withReadyHold("2026-03-09");
  run(context(db));
  assert.deepEqual({ ...db.prepare("SELECT status FROM holds WHERE id = 1").get() }, { status: "expired" });
  assert.deepEqual({ ...db.prepare("SELECT status FROM items WHERE id = 1").get() }, { status: "available" });
});

test("the item goes to the next patron in line, who gets a notice", () => {
  const db = withReadyHold("2026-03-09");
  db.exec(`INSERT INTO holds (id, library_id, title_id, member_id, pickup_branch_id, placed_at)
           VALUES (2, 1, 1, 2, 1, '2026-02-25T10:00:00.000Z')`);
  run(context(db));
  const next = db.prepare("SELECT status, item_id, ready_on FROM holds WHERE id = 2").get();
  assert.deepEqual({ ...next }, { status: "ready", item_id: 1, ready_on: "2026-03-10" });
  const notice = db.prepare("SELECT member_id, kind, payload FROM outbox").get() as Record<string, string>;
  assert.equal(notice.kind, "hold-ready");
  assert.equal(JSON.parse(notice.payload).title, "The Overstory");
});
