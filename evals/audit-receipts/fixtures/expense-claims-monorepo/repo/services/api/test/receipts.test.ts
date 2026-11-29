import assert from "node:assert/strict";
import { readdirSync } from "node:fs";
import { afterEach, beforeEach, test } from "node:test";
import { line, makeTestApp, type TestApp, type TestPerson } from "./helpers.ts";

let t: TestApp;
let company: number;
let employee: TestPerson;

beforeEach(() => {
  t = makeTestApp();
  company = t.addCompany();
  employee = t.addPerson(company, "employee");
});

afterEach(() => t.cleanup());

const draft = async (person = employee) =>
  (await t.call("POST", "/claims", { token: person.token, body: { title: "Hotel", lines: [line({ amountMinor: 9000 })] } }))
    .json.claim.id as number;

const upload = (id: number, bytes: string, { person = employee, type = "image/png", lineNo = 1 } = {}) =>
  t.call("POST", `/claims/${id}/receipts?line=${lineNo}`, {
    token: person.token,
    body: Buffer.from(bytes),
    headers: { "content-type": type, "x-filename": "../../hotel bill.png" },
  });

test("attaches a receipt to a line and lets the claim through", async () => {
  const id = await draft();
  const res = await upload(id, "png bytes");
  assert.equal(res.status, 201);
  assert.equal(res.json.receipt.filename, "hotel bill.png");
  assert.equal((await t.call("POST", `/claims/${id}/submit`, { token: employee.token })).status, 200);
});

test("downloads a receipt of the claim", async () => {
  const id = await draft();
  const { json } = await upload(id, "png bytes");
  const res = await t.call("GET", `/claims/${id}/receipts/${json.receipt.id}`, { token: employee.token });
  assert.equal(res.status, 200);
  assert.equal(String(res.body), "png bytes");
  assert.equal(res.headers["content-type"], "image/png");
});

test("refuses other file types and missing lines", async () => {
  const id = await draft();
  assert.equal((await upload(id, "x", { type: "text/html" })).status, 415);
  assert.equal((await upload(id, "x", { lineNo: 4 })).status, 404);
});

test("only the employee can attach receipts", async () => {
  const id = await draft();
  const manager = t.addPerson(company, "manager");
  assert.equal((await upload(id, "x", { person: manager })).status, 403);
});

test("another company can't download a claim's receipts", async () => {
  const id = await draft();
  const { json } = await upload(id, "png bytes");
  const outsider = t.addPerson(t.addCompany({ name: "Globex" }), "finance");
  const res = await t.call("GET", `/claims/${id}/receipts/${json.receipt.id}`, { token: outsider.token });
  assert.equal(res.status, 404);
});

test("stores a file once per content", async () => {
  await upload(await draft(), "same bytes");
  await upload(await draft(), "same bytes");
  const folders = readdirSync(t.receiptsDir);
  assert.equal(folders.length, 1);
});
