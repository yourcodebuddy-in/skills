import { currencyExponent } from "./currency.ts";
import type { CurrencyCode } from "./types.ts";

const AMOUNT = /^(-)?(\d{1,12})(?:\.(\d+))?$/;
const THOUSANDS = /\B(?=(\d{3})+(?!\d))/g;

const SYMBOLS: Readonly<Record<string, string>> = { EUR: "€", GBP: "£", JPY: "¥", USD: "$" };

/** Reads "1,234.50" as 123450 for EUR. Throws a RangeError for anything that isn't an amount. */
export const parseMoney = (text: string, currency: CurrencyCode): number => {
  const match = AMOUNT.exec(text.trim().replaceAll(",", ""));
  if (!match) {
    throw new RangeError(`Not an amount: "${text}"`);
  }
  const [, sign, whole = "0", fraction = ""] = match;
  const exponent = currencyExponent(currency);
  if (fraction.length > exponent) {
    throw new RangeError(`${currency} amounts have at most ${exponent} decimals: "${text}"`);
  }
  const minor = Number(whole) * 10 ** exponent + Number(fraction.padEnd(exponent, "0") || "0");
  return sign ? -minor : minor;
};

/** Writes 123450 EUR as "€1,234.50", and currencies without a symbol as "1,234.50 SEK". */
export const formatMoney = (amountMinor: number, currency: CurrencyCode): string => {
  const exponent = currencyExponent(currency);
  const scale = 10 ** exponent;
  const absolute = Math.abs(amountMinor);
  const whole = Math.trunc(absolute / scale).toString().replace(THOUSANDS, ",");
  const fraction = exponent ? `.${String(absolute % scale).padStart(exponent, "0")}` : "";
  const symbol = SYMBOLS[currency];
  const body = symbol ? `${symbol}${whole}${fraction}` : `${whole}${fraction} ${currency}`;
  return amountMinor < 0 ? `-${body}` : body;
};
