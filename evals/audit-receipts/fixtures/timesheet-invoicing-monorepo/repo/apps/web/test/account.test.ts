import assert from "node:assert/strict";
import { after, before, test } from "node:test";
import { signUp, startApp, type TestApp } from "./helpers.ts";

let app: TestApp;
before(async () => {
  app = await startApp();
});
after(() => app.close());

test("signs up, signs out and signs back in", async () => {
  const cookie = await signUp(app, "ana@example.com");
  assert.match(cookie, /^qh_session=/);

  const out = await app.request("POST", "/api/logout", { cookie });
  assert.equal(out.status, 204);
  const afterSignOut = await app.request("POST", "/api/workspaces", { cookie, body: { name: "Studio" } });
  assert.equal(afterSignOut.status, 401);

  const wrong = await app.request("POST", "/api/login", { body: { email: "ana@example.com", password: "not the one" } });
  assert.equal(wrong.status, 401);
  const right = await app.request("POST", "/api/login", { body: { email: "ANA@example.com", password: "correct horse battery" } });
  assert.equal(right.status, 200);
});

test("refuses a second account with the same email", async () => {
  await signUp(app, "ben@example.com");
  const again = await app.request("POST", "/api/signup", { body: { email: "ben@example.com", password: "another long password" } });
  assert.equal(again.status, 409);
});

test("refuses short passwords", async () => {
  const response = await app.request("POST", "/api/signup", { body: { email: "cy@example.com", password: "short" } });
  assert.equal(response.status, 400);
  assert.match(response.body.error, /at least 10/);
});

test("only managers add members", async () => {
  const owner = await signUp(app, "owner@example.com");
  const other = await signUp(app, "other@example.com");
  const workspace = await app.request("POST", "/api/workspaces", { cookie: owner, body: { name: "Studio" } });
  const id = workspace.body.id;

  const added = await app.request("POST", `/api/workspaces/${id}/members`, { cookie: owner, body: { email: "other@example.com" } });
  assert.equal(added.status, 200);
  assert.equal(added.body.role, "member");

  const byMember = await app.request("POST", `/api/workspaces/${id}/members`, { cookie: other, body: { email: "owner@example.com" } });
  assert.equal(byMember.status, 403);
});

test("asks for JSON on API writes", async () => {
  const response = await app.request("POST", "/api/login", { headers: { "content-type": "text/plain" }, body: "x" });
  assert.equal(response.status, 415);
});
