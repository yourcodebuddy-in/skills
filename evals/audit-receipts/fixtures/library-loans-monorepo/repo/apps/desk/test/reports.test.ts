import assert from "node:assert/strict";
import { after, before, test } from "node:test";

import { startDesk } from "./helpers.ts";
import type { Desk } from "./helpers.ts";

let desk: Desk;
before(async () => {
  desk = await startDesk();
  desk.db.exec(`
    INSERT INTO loans (id, library_id, branch_id, item_id, checked_out_on, due_on, returned_on, status)
      VALUES (1, 1, 2, 1, '2026-02-01', '2026-02-22', '2026-02-26', 'returned');
    INSERT INTO fines (library_id, member_id, loan_id, reason, amount_cents, paid_cents, created_on)
      VALUES (1, 1, 1, 'overdue', 75, 25, '2026-02-26');
  `);
});
after(() => desk.close());

test("the fines report totals unpaid fines by branch", async () => {
  const response = await desk.request("/reports/fines", { cookie: await desk.signIn("S100") });
  assert.equal(response.status, 200);
  assert.match(response.text, /<td>Eastside<\/td><td>1<\/td><td>\$0\.50<\/td>/);
  assert.match(response.text, /<td>Main<\/td><td>0<\/td><td>\$0\.00<\/td>/);
  assert.doesNotMatch(response.text, /Oak Park/);
});
