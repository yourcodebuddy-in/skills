import assert from "node:assert/strict";
import { test } from "node:test";
import { formatMoney, parseMoney } from "../src/money.ts";

test("parses amounts into minor units", () => {
  assert.equal(parseMoney("12.50", "EUR"), 1250);
  assert.equal(parseMoney("1,234.5", "EUR"), 123_450);
  assert.equal(parseMoney(" 7 ", "EUR"), 700);
  assert.equal(parseMoney("19.99", "EUR"), 1999);
  assert.equal(parseMoney("1200", "JPY"), 1200);
});

test("parses negative amounts", () => {
  assert.equal(parseMoney("-3.20", "EUR"), -320);
});

test("rejects text that isn't an amount", () => {
  assert.throws(() => parseMoney("12,50 EUR", "EUR"), RangeError);
  assert.throws(() => parseMoney("", "EUR"), RangeError);
  assert.throws(() => parseMoney("1.234", "EUR"), /at most 2 decimals/);
  assert.throws(() => parseMoney("10.5", "JPY"), /at most 0 decimals/);
});

test("formats minor units with the currency symbol", () => {
  assert.equal(formatMoney(123_456, "EUR"), "€1,234.56");
});

test("formats small amounts with leading zeros in the cents", () => {
  assert.equal(formatMoney(5, "EUR"), "€0.05");
  assert.equal(formatMoney(0, "GBP"), "£0.00");
});

test("formats currencies without a symbol after the amount", () => {
  assert.equal(formatMoney(99_900, "SEK"), "999.00 SEK");
  assert.equal(formatMoney(1200, "JPY"), "¥1,200");
});

test("formats thousands with separators", () => {
  assert.equal(formatMoney(123_456, "EUR"), "€1,234.56");
});

test("formats negative amounts with a leading minus", () => {
  assert.equal(formatMoney(-1205, "EUR"), "-€12.05");
});

test("round-trips through parse and format", () => {
  for (const text of ["0.01", "9.99", "1,000.00", "123,456.78"]) {
    assert.equal(formatMoney(parseMoney(text, "USD"), "USD"), `$${text}`);
  }
});
