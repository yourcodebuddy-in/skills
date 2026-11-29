import assert from "node:assert/strict";
import { test } from "node:test";
import { convertMinor, currencyExponent, isSupportedCurrency } from "../src/currency.ts";

const table = { base: "EUR", rates: { USD: 1.08, GBP: 0.86, JPY: 162.5 } };

test("same currency needs no rate", () => {
  assert.deepEqual(convertMinor(1234, "EUR", "EUR", undefined), { amountMinor: 1234, rate: 1 });
});

test("converts from the base currency", () => {
  assert.equal(convertMinor(10_000, "EUR", "USD", table)?.amountMinor, 10_800);
});

test("converts to the base currency, rounding to the nearest cent", () => {
  assert.equal(convertMinor(10_000, "USD", "EUR", table)?.amountMinor, 9259);
});

test("converts between two other currencies through the base", () => {
  assert.equal(convertMinor(10_000, "GBP", "USD", table)?.amountMinor, 12_558);
});

test("handles currencies without minor units", () => {
  assert.equal(convertMinor(16_250, "JPY", "EUR", table)?.amountMinor, 10_000);
  assert.equal(currencyExponent("JPY"), 0);
});

test("returns undefined without a rate", () => {
  assert.equal(convertMinor(100, "SEK", "EUR", table), undefined);
  assert.equal(convertMinor(100, "USD", "EUR", undefined), undefined);
});

test("knows which currencies are supported", () => {
  assert.equal(isSupportedCurrency("CHF"), true);
  assert.equal(isSupportedCurrency("XAU"), false);
  assert.equal(isSupportedCurrency("toString"), false);
});
