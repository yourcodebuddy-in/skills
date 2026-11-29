import assert from "node:assert/strict";
import { afterEach, beforeEach, test } from "node:test";
import { runPayouts } from "../src/payouts/run.ts";
import { fakeBank, line, makeTestApp, submittedClaim, type TestApp, type TestPerson } from "./helpers.ts";

let t: TestApp;
let employee: TestPerson;
let manager: TestPerson;

beforeEach(() => {
  t = makeTestApp();
  const company = t.addCompany();
  employee = t.addPerson(company, "employee", "Ana");
  manager = t.addPerson(company, "manager");
});

afterEach(() => t.cleanup());

const approved = async (lines = [line()]) => {
  const id = await submittedClaim(t, employee, lines);
  await t.call("POST", `/claims/${id}/approve`, { token: manager.token });
  return id;
};

test("pays approved claims once", async () => {
  const id = await approved([line(), line({ amountMinor: 700 })]);
  const bank = fakeBank();
  const ctx = { ...t.ctx, bank };

  assert.deepEqual(await runPayouts(ctx), { paid: 1, skipped: 0, failed: 0 });
  assert.deepEqual(await runPayouts(ctx), { paid: 0, skipped: 0, failed: 0 });
  assert.equal(bank.transfers.length, 1);
  assert.equal(bank.transfers[0]?.amountMinor, 2500);
  assert.equal(bank.transfers[0]?.name, "Ana");

  const res = await t.call("GET", `/claims/${id}`, { token: employee.token });
  assert.equal(res.json.claim.status, "paid");
  assert.equal(res.json.history.at(-1).actor, "system");
});

test("pays the total after removed lines", async () => {
  const id = await submittedClaim(t, employee, [line(), line({ amountMinor: 700 })]);
  await t.call("POST", `/claims/${id}/lines/2/remove`, { token: manager.token, body: { reason: "Personal" } });
  await t.call("POST", `/claims/${id}/approve`, { token: manager.token });
  const bank = fakeBank();
  await runPayouts({ ...t.ctx, bank });
  assert.equal(bank.transfers[0]?.amountMinor, 1800);
});

test("doesn't pay submitted or rejected claims", async () => {
  await submittedClaim(t, employee);
  const rejected = await submittedClaim(t, employee);
  await t.call("POST", `/claims/${rejected}/reject`, { token: manager.token, body: { reason: "No" } });
  const bank = fakeBank();
  await runPayouts({ ...t.ctx, bank });
  assert.equal(bank.transfers.length, 0);
});

test("keeps a claim approved when the bank refuses, and pays it next time", async () => {
  await approved();
  const failing = {
    transfers: [],
    transfer: async () => {
      throw new Error("HTTP 503");
    },
  };
  assert.deepEqual(await runPayouts({ ...t.ctx, bank: failing }), { paid: 0, skipped: 0, failed: 1 });
  const bank = fakeBank();
  assert.equal((await runPayouts({ ...t.ctx, bank })).paid, 1);
});
