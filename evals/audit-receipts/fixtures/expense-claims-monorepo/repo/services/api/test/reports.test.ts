import assert from "node:assert/strict";
import { afterEach, beforeEach, test } from "node:test";
import { parseCsv } from "@outlay/policy";
import { line, makeTestApp, submittedClaim, type TestApp, type TestPerson } from "./helpers.ts";

let t: TestApp;
let employee: TestPerson;
let manager: TestPerson;
let finance: TestPerson;

beforeEach(() => {
  t = makeTestApp();
  const company = t.addCompany();
  employee = t.addPerson(company, "employee", "Ana");
  manager = t.addPerson(company, "manager");
  finance = t.addPerson(company, "finance");
});

afterEach(() => t.cleanup());

const approved = async (lines: ReturnType<typeof line>[]) => {
  const id = await submittedClaim(t, employee, lines);
  await t.call("POST", `/claims/${id}/approve`, { token: manager.token });
  return id;
};

test("totals approved spending per category for a month", async () => {
  await approved([line(), line({ category: "meals", amountMinor: 1500 })]);
  await approved([line({ date: "2026-03-12", amountMinor: 2200 })]);
  await submittedClaim(t, employee, [line({ amountMinor: 999 })]);
  const res = await t.call("GET", "/reports/monthly?month=2026-03", { token: finance.token });
  assert.equal(res.status, 200);
  assert.deepEqual(res.json.categories, [
    { category: "meals", lines: 1, totalMinor: 1500 },
    { category: "travel", lines: 2, totalMinor: 4000 },
  ]);
  assert.equal(res.json.totalMinor, 5500);
});

test("defaults to the current month", async () => {
  const res = await t.call("GET", "/reports/monthly", { token: manager.token });
  assert.equal(res.json.month, "2026-03");
  assert.equal(res.json.to, "2026-03-31");
});

test("employees can't see reports", async () => {
  assert.equal((await t.call("GET", "/reports/monthly", { token: employee.token })).status, 403);
});

test("exports lines of approved claims as CSV", async () => {
  await approved([line()]);
  const res = await t.call("GET", "/exports/claims?from=2026-03-01&to=2026-03-31", { token: finance.token });
  assert.equal(res.status, 200);
  assert.match(res.headers["content-type"] ?? "", /^text\/csv/);
  const rows = parseCsv(String(res.body));
  assert.equal(rows.length, 1);
  assert.equal(rows[0]?.claim, "EXP-00001");
  assert.equal(rows[0]?.employee, "Ana");
  assert.equal(rows[0]?.amount, "18.00");
});

test("exports as JSON", async () => {
  await approved([line()]);
  const res = await t.call("GET", "/exports/claims?from=2026-03-01&to=2026-03-31&format=json", { token: finance.token });
  assert.equal(res.json.rows[0].convertedMinor, 1800);
});

test("refuses unknown formats and bad ranges", async () => {
  const bad = (query: string) => t.call("GET", `/exports/claims?${query}`, { token: finance.token });
  assert.equal((await bad("from=2026-03-01&to=2026-03-31&format=xlsx")).status, 400);
  assert.equal((await bad("from=2026-04-01&to=2026-03-01")).status, 400);
  assert.equal((await bad("from=2026-03-01")).status, 400);
});
