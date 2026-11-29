import assert from "node:assert/strict";
import { after, before, test } from "node:test";

import { BARCODES, CARDS, startDesk } from "./helpers.ts";
import type { Desk } from "./helpers.ts";

let desk: Desk;
let cookie: string;
before(async () => {
  desk = await startDesk();
  cookie = await desk.signIn("S100");
});
after(() => desk.close());

test("checking out sets the due date from the loan rules", async () => {
  const response = await desk.request("/checkout", { cookie, form: { card: CARDS.ada, barcode: BARCODES.overstory1 } });
  assert.equal(response.status, 200);
  assert.match(response.text, /The Overstory is due back Tue, Mar 31\./);
  const loan = desk.db.prepare("SELECT * FROM loans WHERE item_id = 1").get() as { due_on: string; member_id: number };
  assert.deepEqual({ ...loan }.due_on, "2026-03-31");
});

test("an item that is already out can't be checked out again", async () => {
  const response = await desk.request("/checkout", { cookie, form: { card: CARDS.ben, barcode: BARCODES.overstory1 } });
  assert.equal(response.status, 409);
  assert.match(response.text, /already checked out/);
});

test("an unknown card is named in the message", async () => {
  const response = await desk.request("/checkout", { cookie, form: { card: "999", barcode: BARCODES.spirited } });
  assert.equal(response.status, 404);
  assert.match(response.text, /No patron has card 999/);
});

test("another library's items can't be checked out here", async () => {
  const response = await desk.request("/checkout", { cookie, form: { card: CARDS.ada, barcode: BARCODES.middlemarch } });
  assert.equal(response.status, 404);
});

test("a patron who owes too much is refused", async () => {
  desk.db.exec(
    "INSERT INTO fines (library_id, member_id, reason, amount_cents, created_on) VALUES (1, 2, 'overdue', 1200, '2026-02-01')",
  );
  const response = await desk.request("/checkout", { cookie, form: { card: CARDS.ben, barcode: BARCODES.spirited } });
  assert.equal(response.status, 403);
  assert.match(response.text, /Ben Ito can&#39;t borrow: they owe \$12\.00 \(the limit is \$10\.00\)\./);
});

test("an expired card is given as the reason", async () => {
  desk.db.exec("UPDATE members SET card_expires_on = '2026-03-01' WHERE id = 1");
  const response = await desk.request("/checkout", { cookie, form: { card: CARDS.ada, barcode: BARCODES.spirited } });
  assert.match(response.text, /their card has expired/);
  desk.db.exec("UPDATE members SET card_expires_on = '2028-05-01' WHERE id = 1");
});
