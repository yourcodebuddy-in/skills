import assert from "node:assert/strict";
import { test } from "node:test";
import { readClaimFile } from "../src/claim-file.ts";

const CSV = `date,category,description,amount,currency,receipt
2026-03-02,Travel,Train,89.90,eur,receipts/train.pdf
2026-03-02,meals,"Lunch, client",42.50,EUR,
2026-03-03,lodging,Hotel,"1,128.00",EUR,receipts/hotel.pdf
`;

test("reads lines, amounts and receipts", () => {
  const file = readClaimFile("claims/Hamburg trip.csv", CSV);
  assert.deepEqual(file.errors, []);
  assert.equal(file.payload.title, "Hamburg trip");
  assert.deepEqual(
    file.payload.lines.map((line) => [line.category, line.amountMinor, line.currency]),
    [
      ["travel", 8990, "EUR"],
      ["meals", 4250, "EUR"],
      ["lodging", 112_800, "EUR"],
    ],
  );
  assert.deepEqual([...file.receipts], [
    [1, "receipts/train.pdf"],
    [3, "receipts/hotel.pdf"],
  ]);
});

test("reports bad rows with their line numbers", () => {
  const file = readClaimFile("x.csv", "date,category,description,amount,currency\n2026-03-02,food,Lunch,12,EUR\n2026-03-02,meals,Lunch,12.345,EUR\n");
  assert.deepEqual(file.errors, [
    "Line 1: category must be one of travel, meals, lodging, mileage, equipment, other",
    'Line 2: EUR amounts have at most 2 decimals: "12.345"',
  ]);
});

test("reports missing columns", () => {
  assert.deepEqual(readClaimFile("x.csv", "date,amount\n2026-03-02,12\n").errors, [
    "Missing columns: category, description, currency",
  ]);
  assert.deepEqual(readClaimFile("x.csv", "").errors, ["The file has no expense lines"]);
});
