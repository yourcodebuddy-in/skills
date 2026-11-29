import assert from "node:assert/strict";
import { after, before, test } from "node:test";

import { CARDS, startDesk } from "./helpers.ts";
import type { Desk } from "./helpers.ts";

let desk: Desk;
let cookie: string;
before(async () => {
  desk = await startDesk();
  cookie = await desk.signIn("S100");
});
after(() => desk.close());

test("placing a hold puts the patron in line", async () => {
  const first = await desk.request("/holds", { cookie, form: { card: CARDS.ada, titleId: "2" } });
  assert.match(first.text, /Hold placed on Spirited Away for Ada Okafor/);
  desk.setNow("2026-03-10T16:00:00Z");
  const second = await desk.request("/holds", { cookie, form: { card: CARDS.ben, titleId: "2" } });
  assert.match(second.text, /number 1 in line/);
  assert.match(second.text, /number 2 in line/);
});

test("a hold on another library's title is refused", async () => {
  const response = await desk.request("/holds", { cookie, form: { card: CARDS.ada, titleId: "3" } });
  assert.equal(response.status, 404);
  assert.match(response.text, /no title number 3/);
});
