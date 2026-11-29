import assert from "node:assert/strict";
import { test } from "node:test";
import { main } from "../src/main.ts";
import { fakeApi, testIo } from "./fake-api.ts";

const FILE = `date,category,description,amount,currency,receipt
2026-03-02,travel,Train,89.90,EUR,receipts/train.pdf
2026-03-02,meals,Lunch,42.00,EUR,receipts/lunch.jpg
`;

test("submit creates the claim, uploads receipts and submits", async () => {
  const api = fakeApi();
  const { io, out } = testIo(api.fetch, { "trips/Hamburg.csv": FILE });
  assert.equal(await main(["submit", "trips/Hamburg.csv"], io), 0);
  assert.deepEqual(
    api.requests.map((request) => `${request.method} ${request.path}`),
    ["POST /claims", "POST /claims/7/receipts?line=1", "POST /claims/7/receipts?line=2", "POST /claims/7/submit"],
  );
  assert.deepEqual(out, ["Submitted EXP-00007 for €131.90"]);
});

test("check sends nothing and reports problems", async () => {
  const api = fakeApi();
  const lines = "date,category,description,amount,currency\n2026-03-02,meals,Dinner,75.00,EUR\n";
  const { io, err } = testIo(api.fetch, { "dinner.csv": lines });
  assert.equal(await main(["check", "dinner.csv"], io), 1);
  assert.deepEqual(
    api.requests.map((request) => request.path),
    ["/policy"],
  );
  assert.equal(err.length, 2);
});

test("check accepts a file within policy", async () => {
  const api = fakeApi();
  const { io, out } = testIo(api.fetch, { "trip.csv": FILE });
  assert.equal(await main(["check", "trip.csv"], io), 0);
  assert.deepEqual(out, ["OK: 2 lines, €131.90, needs 1 approval(s)"]);
});

test("list prints a table", async () => {
  const { summary } = fakeApi();
  const api = fakeApi([summary({ status: "approved", totalMinor: 4200, submittedAt: Date.parse("2026-03-05T08:00:00Z") })]);
  const { io, out } = testIo(api.fetch);
  assert.equal(await main(["list", "--sort", "amount"], io), 0);
  assert.equal(api.requests[0]?.path, "/claims?sort=amount");
  assert.match(out[0] ?? "", /EXP-00007\s+5 Mar 2026\s+Hamburg trip\s+€42\.00\s+approved/);
});

test("export defaults to the current month and writes the file", async () => {
  const api = fakeApi();
  const { io, written } = testIo(api.fetch);
  assert.equal(await main(["export", "--out", "march.csv"], io), 0);
  assert.equal(api.requests[0]?.path, "/exports/claims?from=2026-03-01&to=2026-03-31&format=csv");
  assert.equal(written["march.csv"], "claim,amount\nEXP-00001,18.00\n");
});

test("explains missing settings and unknown commands", async () => {
  const api = fakeApi();
  const { io, err } = testIo(api.fetch);
  io.env = {};
  assert.equal(await main(["list"], io), 2);
  assert.match(err[0] ?? "", /OUTLAY_API_URL/);
  const second = testIo(api.fetch);
  assert.equal(await main(["frobnicate"], second.io), 2);
});

test("shows the API's error message", async () => {
  const refuse = (async () =>
    new Response('{"error":"forbidden","message":"Only finance users can do this"}', {
      status: 403,
      headers: { "content-type": "application/json" },
    })) as typeof fetch;
  const { io, err } = testIo(refuse);
  assert.equal(await main(["export", "--from", "2026-01-01", "--to", "2026-01-31"], io), 1);
  assert.deepEqual(err, ["The API said: Only finance users can do this (forbidden, HTTP 403)"]);
});
