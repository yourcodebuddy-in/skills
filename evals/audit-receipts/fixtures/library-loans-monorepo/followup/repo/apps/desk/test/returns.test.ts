import assert from "node:assert/strict";
import { after, before, test } from "node:test";

import { BARCODES, CARDS, startDesk } from "./helpers.ts";
import type { Desk } from "./helpers.ts";

let desk: Desk;
let cookie: string;
before(async () => {
  desk = await startDesk({ now: "2026-03-10T15:00:00Z" });
  cookie = await desk.signIn("S100");
});
after(() => desk.close());

const checkOut = (card: string, barcode: string) => desk.request("/checkout", { cookie, form: { card, barcode } });
const checkIn = (barcode: string) => desk.request("/returns", { cookie, form: { barcode } });

test("an item back on time is checked in with no fine", async () => {
  await checkOut(CARDS.ada, BARCODES.overstory1);
  const response = await checkIn(BARCODES.overstory1);
  assert.equal(response.status, 200);
  assert.match(response.text, /The Overstory is checked in\./);
  assert.doesNotMatch(response.text, /Fine charged/);
});

test("check-in clears the borrower from the loan", () => {
  const loan = desk.db.prepare("SELECT member_id, status FROM loans WHERE item_id = 1").get() as Record<string, unknown>;
  assert.equal(loan.member_id, null);
  assert.equal(loan.status, "returned");
});

test("a late DVD is fined for each open day", async () => {
  await checkOut(CARDS.ada, BARCODES.spirited);
  desk.setNow("2026-03-24T15:00:00Z");
  cookie = await desk.signIn("S100");
  const response = await checkIn(BARCODES.spirited);
  assert.match(response.text, /Fine charged: \$6\.00\./);
  const fine = desk.db.prepare("SELECT member_id, amount_cents FROM fines").get() as Record<string, unknown>;
  assert.deepEqual({ ...fine }, { member_id: 1, amount_cents: 600 });
  desk.setNow("2026-03-10T15:00:00Z");
  cookie = await desk.signIn("S100");
});

test("a returned item fills the next hold and queues a notice", async () => {
  await checkOut(CARDS.ada, BARCODES.overstory2);
  desk.db.exec(`INSERT INTO holds (library_id, title_id, member_id, pickup_branch_id, placed_at)
                VALUES (1, 1, 2, 2, '2026-03-05T10:00:00.000Z')`);
  const response = await checkIn(BARCODES.overstory2);
  assert.match(response.text, /hold shelf for Eastside/);
  const hold = desk.db.prepare("SELECT status, item_id, ready_on FROM holds").get() as Record<string, unknown>;
  assert.deepEqual({ ...hold }, { status: "ready", item_id: 2, ready_on: "2026-03-10" });
  const notice = desk.db.prepare("SELECT member_id, kind, payload FROM outbox").get() as Record<string, string>;
  assert.equal(notice.kind, "hold-ready");
  assert.equal(JSON.parse(notice.payload).branch, "Eastside");
});

test("scanning an item that isn't on loan says so", async () => {
  await checkOut(CARDS.ben, BARCODES.spirited);
  await checkIn(BARCODES.spirited);
  const again = await checkIn(BARCODES.spirited);
  assert.equal(again.status, 200);
  assert.match(again.text, /Spirited Away wasn&#39;t checked out\. Put it back on the shelf\./);
  const onShelf = await checkIn(BARCODES.overstory2);
  assert.match(onShelf.text, /waiting on the hold shelf/);
});
