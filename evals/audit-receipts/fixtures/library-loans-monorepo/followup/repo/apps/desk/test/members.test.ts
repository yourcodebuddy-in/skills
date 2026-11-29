import assert from "node:assert/strict";
import { after, before, test } from "node:test";

import { CARDS, startDesk } from "./helpers.ts";
import type { Desk } from "./helpers.ts";

let desk: Desk;
let riverside: string;
let oakPark: string;
before(async () => {
  desk = await startDesk();
  riverside = await desk.signIn("S100");
  oakPark = await desk.signIn("S200");
});
after(() => desk.close());

test("search finds patrons by name or card", async () => {
  const byName = await desk.request("/members?q=okaf", { cookie: riverside });
  assert.match(byName.text, /Okafor, Ada/);
  const byCard = await desk.request(`/members?q=${CARDS.ben}`, { cookie: riverside });
  assert.match(byCard.text, /Ito, Ben/);
});

test("search only finds patrons of the staff member's library", async () => {
  const response = await desk.request("/members?q=Marsh", { cookie: riverside });
  assert.match(response.text, /No patrons match/);
});

test("search accepts any sort value", async () => {
  for (const sort of ["card", "joined", "name; DROP TABLE members", "__proto__"]) {
    const response = await desk.request(`/members?q=a&sort=${encodeURIComponent(sort)}`, { cookie: riverside });
    assert.equal(response.status, 200);
  }
});

test("another library's patron page is not found", async () => {
  const response = await desk.request("/members/1", { cookie: oakPark });
  assert.equal(response.status, 404);
});

test("the patron page lists loans, holds and fines", async () => {
  const response = await desk.request("/members/1", { cookie: riverside });
  assert.match(response.text, /Nothing checked out/);
  assert.match(response.text, /No holds/);
  assert.match(response.text, /Nothing owed/);
});

test("contact details and the notice preference are saved", async () => {
  const response = await desk.request("/members/1/contact", {
    cookie: riverside,
    form: { email: "ada@example.org", phone: "+1 312 555 0199", notifyBy: "text" },
  });
  assert.equal(response.status, 200);
  const row = desk.db.prepare("SELECT phone, notify_by FROM members WHERE id = 1").get() as Record<string, string>;
  assert.deepEqual({ ...row }, { phone: "+1 312 555 0199", notify_by: "text" });
});

test("text notices need a mobile number", async () => {
  const response = await desk.request("/members/1/contact", {
    cookie: riverside,
    form: { email: "ada@example.org", phone: "", notifyBy: "text" },
  });
  assert.equal(response.status, 400);
  assert.match(response.text, /Add a mobile number/);
});

test("the kiosk can read a patron's loans", async () => {
  await desk.request("/checkout", { cookie: riverside, form: { card: CARDS.ada, barcode: "31000000000011" } });
  const response = await desk.request("/members/1/loans.json", { cookie: riverside });
  const { loans } = JSON.parse(response.text);
  assert.equal(loans.length, 1);
  assert.equal(loans[0].title, "The Overstory");
});

test("the kiosk can't read another library's patron's loans", async () => {
  const response = await desk.request("/members/1/loans.json", { cookie: oakPark });
  assert.deepEqual(JSON.parse(response.text), { loans: [] });
});
