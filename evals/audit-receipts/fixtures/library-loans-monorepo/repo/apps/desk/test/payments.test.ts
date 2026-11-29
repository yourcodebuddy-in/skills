import assert from "node:assert/strict";
import { after, before, test } from "node:test";

import { startDesk } from "./helpers.ts";
import type { Desk } from "./helpers.ts";

let desk: Desk;
let cookie: string;
before(async () => {
  desk = await startDesk();
  cookie = await desk.signIn("S100");
  desk.db.exec(
    "INSERT INTO fines (id, library_id, member_id, reason, amount_cents, created_on) VALUES (1, 1, 1, 'overdue', 750, '2026-03-01')",
  );
});
after(() => desk.close());

const paid = () => (desk.db.prepare("SELECT paid_cents FROM fines WHERE id = 1").get() as { paid_cents: number }).paid_cents;

test("a payment is recorded against the fine", async () => {
  const response = await desk.request("/members/1/payments", { cookie, form: { fineId: "1", amount: "2.50" } });
  assert.equal(response.status, 200);
  assert.equal(paid(), 250);
  assert.match(response.text, /\$5\.00 left/);
});

test("paying more than is left pays the fine off", async () => {
  await desk.request("/members/1/payments", { cookie, form: { fineId: "1", amount: "20" } });
  assert.equal(paid(), 750);
});

test("an amount that isn't a number is refused", async () => {
  const response = await desk.request("/members/1/payments", { cookie, form: { fineId: "1", amount: "lots" } });
  assert.equal(response.status, 400);
});

test("another library's staff can't record a payment", async () => {
  const other = await desk.signIn("S200");
  const response = await desk.request("/members/1/payments", { cookie: other, form: { fineId: "1", amount: "1" } });
  assert.equal(response.status, 404);
});
