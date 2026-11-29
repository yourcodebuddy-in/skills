import assert from "node:assert/strict";
import { test } from "node:test";

import { run } from "../src/jobs/bill-lost-items.ts";
import { context, fakeCatalog, testDatabase } from "./helpers.ts";

test("a loan four weeks overdue is billed as lost", async () => {
  const catalog = await fakeCatalog();
  const db = testDatabase();
  db.exec(`INSERT INTO loans (id, library_id, branch_id, item_id, member_id, checked_out_on, due_on)
           VALUES (1, 1, 1, 1, 1, '2026-01-19', '2026-02-09')`);
  await run(context(db, { catalogUrl: catalog.url }));
  await catalog.close();

  const fines = db.prepare("SELECT member_id, reason, amount_cents FROM fines").all();
  assert.deepEqual(fines.map((row) => ({ ...row })), [{ member_id: 1, reason: "lost", amount_cents: 2399 }]);
  assert.deepEqual({ ...db.prepare("SELECT status FROM loans").get() }, { status: "lost" });
  assert.deepEqual({ ...db.prepare("SELECT status FROM items WHERE id = 1").get() }, { status: "lost" });
  assert.deepEqual(catalog.paths, ["/items/31000000000011/missing"]);
});

test("a loan less than four weeks overdue is left alone", async () => {
  const db = testDatabase();
  db.exec(`INSERT INTO loans (id, library_id, branch_id, item_id, member_id, checked_out_on, due_on)
           VALUES (1, 1, 1, 1, 1, '2026-01-21', '2026-02-11')`);
  await run(context(db));
  assert.equal(db.prepare("SELECT COUNT(*) AS n FROM fines").get()?.n, 0);
});
