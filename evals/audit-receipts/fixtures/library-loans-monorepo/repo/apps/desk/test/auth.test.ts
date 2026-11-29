import assert from "node:assert/strict";
import { after, before, test } from "node:test";

import { hashPassword, verifyPassword } from "../src/auth.ts";
import { PASSWORD, startDesk } from "./helpers.ts";
import type { Desk } from "./helpers.ts";

let desk: Desk;
before(async () => {
  desk = await startDesk();
});
after(() => desk.close());

test("pages need a signed-in staff member", async () => {
  const response = await desk.request("/checkout");
  assert.equal(response.status, 303);
  assert.equal(response.headers.get("location"), "/sign-in");
});

test("a wrong password is refused", async () => {
  const response = await desk.request("/sign-in", { form: { staffNumber: "S100", password: "nope" } });
  assert.equal(response.status, 401);
  assert.match(response.text, /don&#39;t match/);
});

test("signing in sets a session cookie that opens the desk", async () => {
  const cookie = await desk.signIn("S100");
  const response = await desk.request("/checkout", { cookie });
  assert.equal(response.status, 200);
  assert.match(response.text, /Priya Shah/);
});

test("a session stops working after it expires", async () => {
  const cookie = await desk.signIn("S100");
  desk.setNow("2026-03-11T02:00:00Z");
  assert.equal((await desk.request("/checkout", { cookie })).status, 303);
  desk.setNow("2026-03-10T15:00:00Z");
});

test("signing out ends the session", async () => {
  const cookie = await desk.signIn("S100");
  await desk.request("/sign-out", { cookie, form: {} });
  assert.equal((await desk.request("/checkout", { cookie })).status, 303);
});

test("passwords are hashed with a salt", () => {
  const first = hashPassword(PASSWORD);
  assert.notEqual(first, hashPassword(PASSWORD));
  assert.equal(verifyPassword(PASSWORD, first), true);
  assert.equal(verifyPassword("wrong", first), false);
});
