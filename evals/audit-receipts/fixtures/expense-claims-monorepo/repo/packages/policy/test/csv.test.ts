import assert from "node:assert/strict";
import { test } from "node:test";
import { parseCsv, toCsv } from "../src/csv.ts";

test("reads rows keyed by the header", () => {
  const rows = parseCsv("Date,Amount,Description\n2026-03-02,12.50,Taxi\n\n2026-03-03,8.00,Lunch\n");
  assert.deepEqual(rows, [
    { date: "2026-03-02", amount: "12.50", description: "Taxi" },
    { date: "2026-03-03", amount: "8.00", description: "Lunch" },
  ]);
});

test("reads quoted fields with commas and quotes", () => {
  const [row] = parseCsv('description,amount\r\n"Dinner, client ""A""",54.00\r\n');
  assert.deepEqual(row, { description: 'Dinner, client "A"', amount: "54.00" });
});

test("ignores a byte order mark", () => {
  assert.deepEqual(parseCsv("﻿a\n1\n"), [{ a: "1" }]);
});

test("writes CSV and quotes when needed", () => {
  const text = toCsv(["name", "note"], [["Ana", 'said "hi", left'], ["Bo", null]]);
  assert.equal(text, 'name,note\nAna,"said ""hi"", left"\nBo,\n');
});

test("round-trips what it writes", () => {
  const text = toCsv(["a", "b"], [["x,y", 'q"'], ["1", "2"]]);
  assert.deepEqual(parseCsv(text), [
    { a: "x,y", b: 'q"' },
    { a: "1", b: "2" },
  ]);
});
