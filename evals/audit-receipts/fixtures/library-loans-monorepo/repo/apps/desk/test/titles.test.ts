import assert from "node:assert/strict";
import { createServer } from "node:http";
import type { AddressInfo } from "node:net";
import { after, before, test } from "node:test";

import { startDesk } from "./helpers.ts";
import type { Desk } from "./helpers.ts";

const catalogue = createServer((req, res) => {
  if (req.url === "/records/isbn/9780374104092") {
    res.writeHead(200, { "content-type": "application/json" });
    res.end(JSON.stringify({ isbn: "9780374104092", name: "Annihilation", material: "book" }));
    return;
  }
  res.writeHead(404).end();
});

let desk: Desk;
let cookie: string;
before(async () => {
  await new Promise<void>((resolve) => catalogue.listen(0, "127.0.0.1", resolve));
  const { port } = catalogue.address() as AddressInfo;
  desk = await startDesk({ config: { catalogUrl: `http://127.0.0.1:${port}` } });
  cookie = await desk.signIn("S100");
});
after(async () => {
  await desk.close();
  catalogue.close();
});

test("a new title is added from its catalogue record", async () => {
  const response = await desk.request("/titles", {
    cookie,
    form: { isbn: "978-0-374-10409-2", barcode: "31000000000045", replacement: "16.99" },
  });
  assert.equal(response.status, 201);
  assert.equal(JSON.parse(response.text).name, "Annihilation");
  const item = desk.db.prepare("SELECT replacement_cents FROM items WHERE barcode = '31000000000045'").get();
  assert.deepEqual({ ...item }, { replacement_cents: 1699 });
});

test("an ISBN the catalogue doesn't know is reported", async () => {
  const response = await desk.request("/titles", {
    cookie,
    form: { isbn: "9780000000000", barcode: "31000000000052", replacement: "10" },
  });
  assert.equal(response.status, 404);
  assert.match(response.text, /no record for ISBN 9780000000000/);
});

test("a replacement cost that isn't an amount is refused", async () => {
  const response = await desk.request("/titles", {
    cookie,
    form: { isbn: "9780374104092", barcode: "31000000000060", replacement: "16,99" },
  });
  assert.equal(response.status, 400);
});
