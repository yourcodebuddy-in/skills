import assert from "node:assert/strict";
import { test } from "node:test";

import { run } from "../src/jobs/overdue-notices.ts";
import { context, testDatabase } from "./helpers.ts";

test("an item due yesterday gets one overdue notice", () => {
  const db = testDatabase();
  db.exec(`
    INSERT INTO loans (library_id, branch_id, item_id, member_id, checked_out_on, due_on) VALUES
      (1, 1, 1, 1, '2026-02-16', '2026-03-09'),
      (1, 1, 2, 2, '2026-03-03', '2026-03-10');
    INSERT INTO fines (library_id, member_id, reason, amount_cents, created_on) VALUES (1, 1, 'overdue', 300, '2026-02-01');
  `);
  run(context(db));
  const rows = db.prepare("SELECT member_id, kind, payload FROM outbox").all() as Record<string, string | number>[];
  assert.equal(rows.length, 1);
  assert.equal(rows[0]?.member_id, 1);
  assert.deepEqual(JSON.parse(String(rows[0]?.payload)), { title: "The Overstory", dueOn: "2026-03-09", owedCents: 300 });
});
