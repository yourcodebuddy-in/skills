import assert from "node:assert/strict";
import { afterEach, beforeEach, test } from "node:test";
import { line, makeTestApp, submittedClaim, type TestApp, type TestPerson } from "./helpers.ts";

let t: TestApp;
let company: number;
let employee: TestPerson;
let manager: TestPerson;

beforeEach(() => {
  t = makeTestApp();
  company = t.addCompany();
  employee = t.addPerson(company, "employee", "Ana");
  manager = t.addPerson(company, "manager", "Ben");
});

afterEach(() => t.cleanup());

test("needs a token", async () => {
  assert.equal((await t.call("GET", "/claims")).status, 401);
  assert.equal((await t.call("GET", "/claims", { token: "nope" })).status, 401);
  assert.equal((await t.call("GET", "/health")).status, 200);
});

test("creates a draft claim", async () => {
  const res = await t.call("POST", "/claims", { token: employee.token, body: { title: "Berlin trip", lines: [line()] } });
  assert.equal(res.status, 201);
  assert.equal(res.json.claim.status, "draft");
  assert.equal(res.json.claim.number, "EXP-00001");
  assert.equal(res.json.claim.submittedAt, null);
});

test("refuses a malformed claim", async () => {
  const res = await t.call("POST", "/claims", {
    token: employee.token,
    body: { title: "Trip", lines: [line(), line({ date: "10/03/2026" })] },
  });
  assert.equal(res.status, 400);
  assert.equal(res.json.error, "invalid_input");
});

test("submits a claim and records when", async () => {
  const id = await submittedClaim(t, employee, [line(), line({ category: "meals", amountMinor: 2400 })]);
  const res = await t.call("GET", `/claims/${id}`, { token: employee.token });
  assert.equal(res.json.claim.status, "submitted");
  assert.equal(res.json.claim.totalMinor, 4200);
  assert.equal(typeof res.json.claim.submittedAt, "number");
  assert.deepEqual(
    res.json.history.map((event: { kind: string }) => event.kind),
    ["created", "submitted"],
  );
});

test("answers 422 with the policy flags", async () => {
  const created = await t.call("POST", "/claims", {
    token: employee.token,
    body: { title: "Dinner", lines: [line({ category: "meals", amountMinor: 9000 })] },
  });
  const res = await t.call("POST", `/claims/${created.json.claim.id}/submit`, { token: employee.token });
  assert.equal(res.status, 422);
  assert.deepEqual(
    res.json.flags.map((flag: { code: string }) => flag.code),
    ["receipt_missing", "over_daily_limit"],
  );
});

test("converts other currencies at the rate for the line's day", async () => {
  const finance = t.addPerson(company, "finance");
  await t.call("PUT", "/rates/2026-03-10", { token: finance.token, body: { rates: { USD: 1.25 } } });
  const id = await submittedClaim(t, employee, [line({ currency: "USD", amountMinor: 2000 })]);
  const res = await t.call("GET", `/claims/${id}`, { token: employee.token });
  assert.equal(res.json.claim.totalMinor, 1600);
  assert.equal(res.json.lines[0].rate, 0.8);
});

test("employees list only their own claims, managers the company's", async () => {
  const other = t.addPerson(company, "employee", "Cid");
  await submittedClaim(t, employee);
  await submittedClaim(t, other);
  const mine = await t.call("GET", "/claims", { token: employee.token });
  const all = await t.call("GET", "/claims", { token: manager.token });
  assert.equal(mine.json.claims.length, 1);
  assert.equal(all.json.claims.length, 2);
});

test("sorts the list", async () => {
  await submittedClaim(t, employee, [line({ amountMinor: 500 })]);
  await submittedClaim(t, employee, [line({ amountMinor: 900 })]);
  const byAmount = await t.call("GET", "/claims?sort=amount", { token: manager.token });
  assert.deepEqual(
    byAmount.json.claims.map((claim: { totalMinor: number }) => claim.totalMinor),
    [900, 500],
  );
  const oldest = await t.call("GET", "/claims?sort=oldest", { token: manager.token });
  assert.equal(oldest.json.claims[0].totalMinor, 500);
});

test("hides other companies' claims", async () => {
  const id = await submittedClaim(t, employee);
  const elsewhere = t.addPerson(t.addCompany({ name: "Globex" }), "manager");
  assert.equal((await t.call("GET", `/claims/${id}`, { token: elsewhere.token })).status, 404);
  assert.equal((await t.call("GET", "/claims", { token: elsewhere.token })).json.claims.length, 0);
});

test("deletes a draft but not a submitted claim", async () => {
  const created = await t.call("POST", "/claims", { token: employee.token, body: { title: "Oops", lines: [line()] } });
  const id = created.json.claim.id;
  assert.equal((await t.call("DELETE", `/claims/${id}`, { token: employee.token })).status, 204);
  assert.equal((await t.call("GET", `/claims/${id}`, { token: employee.token })).status, 404);

  const submitted = await submittedClaim(t, employee);
  assert.equal((await t.call("DELETE", `/claims/${submitted}`, { token: employee.token })).status, 409);
});
