import assert from "node:assert/strict";
import { test } from "node:test";

import { createServer } from "node:http";
import type { AddressInfo } from "node:net";

import { runNightly } from "../src/run.ts";
import { NIGHTLY } from "../src/schedule.ts";
import { context, fakeCatalog, testDatabase } from "./helpers.ts";

const withLostLoan = () => {
  const db = testDatabase();
  db.exec(`INSERT INTO loans (id, library_id, branch_id, item_id, member_id, checked_out_on, due_on)
           VALUES (1, 1, 1, 1, 1, '2026-01-12', '2026-02-02')`);
  return db;
};

test("every scheduled job loads and runs on an empty night", async () => {
  const results = await runNightly(context(testDatabase()));
  assert.deepEqual(
    results.map((result) => [result.name, result.ok]),
    NIGHTLY.map((name) => [name, true]),
  );
});

test("a job that fails is tried again", async () => {
  let calls = 0;
  const catalogue = createServer((_req, res) => {
    calls += 1;
    res.writeHead(calls === 1 ? 503 : 204).end();
  });
  await new Promise<void>((resolve) => catalogue.listen(0, "127.0.0.1", resolve));
  const catalogUrl = `http://127.0.0.1:${(catalogue.address() as AddressInfo).port}`;
  const [result] = await runNightly(context(withLostLoan(), { catalogUrl }), ["bill-lost-items"]);
  catalogue.close();
  assert.deepEqual(result, { name: "bill-lost-items", ok: true, attempts: 2 });
});

test("a job that keeps failing is reported, and the rest still run", async () => {
  const catalogue = await fakeCatalog(503);
  const results = await runNightly(context(withLostLoan(), { catalogUrl: catalogue.url }), [
    "bill-lost-items",
    "expire-holds",
  ]);
  await catalogue.close();
  assert.deepEqual(
    results.map((result) => [result.name, result.ok, result.attempts]),
    [
      ["bill-lost-items", false, 2],
      ["expire-holds", true, 1],
    ],
  );
});
