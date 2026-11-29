import assert from "node:assert/strict";
import { afterEach, beforeEach, test } from "node:test";
import { line, makeTestApp, submittedClaim, type TestApp, type TestPerson } from "./helpers.ts";

let t: TestApp;
let company: number;
let employee: TestPerson;
let manager: TestPerson;
let finance: TestPerson;

beforeEach(() => {
  t = makeTestApp();
  company = t.addCompany({ policy: { secondApprovalFromMinor: 50_000 } });
  employee = t.addPerson(company, "employee");
  manager = t.addPerson(company, "manager");
  finance = t.addPerson(company, "finance");
});

afterEach(() => t.cleanup());

const big = [line({ category: "equipment", amountMinor: 60_000 })];

const withReceipt = async (lines: ReturnType<typeof line>[]) => {
  const created = await t.call("POST", "/claims", { token: employee.token, body: { title: "Laptop", lines } });
  const id = created.json.claim.id;
  await t.call("POST", `/claims/${id}/receipts?line=1`, {
    token: employee.token,
    body: Buffer.from("%PDF-1.7 receipt"),
    headers: { "content-type": "application/pdf" },
  });
  await t.call("POST", `/claims/${id}/submit`, { token: employee.token });
  return id;
};

test("a manager approves a small claim", async () => {
  const id = await submittedClaim(t, employee);
  const res = await t.call("POST", `/claims/${id}/approve`, { token: manager.token });
  assert.equal(res.status, 200);
  assert.equal(res.json.claim.status, "approved");
});

test("employees can't approve, nor can anyone approve their own claim", async () => {
  const id = await submittedClaim(t, employee);
  assert.equal((await t.call("POST", `/claims/${id}/approve`, { token: employee.token })).status, 403);
  const own = await submittedClaim(t, manager);
  assert.equal((await t.call("POST", `/claims/${own}/approve`, { token: manager.token })).json.error, "own_claim");
});

test("a large claim needs a second approval from finance", async () => {
  const id = await withReceipt(big);
  const first = await t.call("POST", `/claims/${id}/approve`, { token: manager.token });
  assert.equal(first.json.claim.status, "submitted");
  assert.equal(first.json.claim.approvalsRequired, 2);

  const otherManager = t.addPerson(company, "manager");
  assert.equal((await t.call("POST", `/claims/${id}/approve`, { token: otherManager.token })).status, 403);
  assert.equal((await t.call("POST", `/claims/${id}/approve`, { token: manager.token })).status, 409);

  const second = await t.call("POST", `/claims/${id}/approve`, { token: finance.token });
  assert.equal(second.json.claim.status, "approved");
});

test("rejects with a reason, and the employee can resubmit", async () => {
  const id = await submittedClaim(t, employee);
  assert.equal((await t.call("POST", `/claims/${id}/reject`, { token: manager.token, body: {} })).status, 400);
  const res = await t.call("POST", `/claims/${id}/reject`, { token: manager.token, body: { reason: "Wrong project" } });
  assert.equal(res.json.claim.status, "rejected");
  const again = await t.call("POST", `/claims/${id}/submit`, { token: employee.token });
  assert.equal(again.json.claim.status, "submitted");
});

test("removing a line lowers the total and is recorded", async () => {
  const id = await submittedClaim(t, employee, [line(), line({ amountMinor: 900, description: "Snacks" })]);
  const res = await t.call("POST", `/claims/${id}/lines/2/remove`, { token: manager.token, body: { reason: "Not business" } });
  assert.equal(res.json.claim.totalMinor, 1800);
  const shown = await t.call("GET", `/claims/${id}`, { token: manager.token });
  assert.equal(shown.json.lines[1].removed, true);
  assert.equal(shown.json.history.at(-1).kind, "line_removed");
});

test("tells approvers and the employee", async () => {
  const id = await submittedClaim(t, employee);
  await t.call("POST", `/claims/${id}/approve`, { token: manager.token });
  const rows = t.db.prepare("SELECT user_id, subject FROM notifications ORDER BY id").all();
  assert.deepEqual(
    rows.map((row) => row.user_id),
    [manager.id, employee.id],
  );
});
