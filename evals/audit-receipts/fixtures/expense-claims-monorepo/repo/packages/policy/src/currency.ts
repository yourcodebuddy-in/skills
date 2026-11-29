import type { CurrencyCode } from "./types.ts";

const EXPONENTS: Readonly<Record<string, number>> = {
  CHF: 2,
  DKK: 2,
  EUR: 2,
  GBP: 2,
  JPY: 0,
  NOK: 2,
  PLN: 2,
  SEK: 2,
  USD: 2,
};

export const SUPPORTED_CURRENCIES: readonly CurrencyCode[] = Object.keys(EXPONENTS);

export const isSupportedCurrency = (code: string): code is CurrencyCode => Object.hasOwn(EXPONENTS, code);

/** Digits after the decimal point: 2 for EUR, 0 for JPY. */
export const currencyExponent = (code: CurrencyCode): number => {
  const exponent = EXPONENTS[code];
  if (exponent === undefined) {
    throw new RangeError(`Unsupported currency: ${code}`);
  }
  return exponent;
};

/** Units of each currency per one unit of `base`, for one day. */
export interface RateTable {
  base: CurrencyCode;
  rates: Readonly<Record<CurrencyCode, number>>;
}

const perBase = (table: RateTable, code: CurrencyCode): number | undefined =>
  code === table.base ? 1 : table.rates[code];

export interface Conversion {
  amountMinor: number;
  rate: number;
}

/**
 * Converts an amount between currencies, rounding once to the nearest minor unit of `to`.
 * Returns undefined when the table has no rate for either currency.
 */
export const convertMinor = (
  amountMinor: number,
  from: CurrencyCode,
  to: CurrencyCode,
  table: RateTable | undefined,
): Conversion | undefined => {
  if (from === to) {
    return { amountMinor, rate: 1 };
  }
  if (!table) {
    return undefined;
  }
  const fromRate = perBase(table, from);
  const toRate = perBase(table, to);
  if (!(fromRate && toRate)) {
    return undefined;
  }
  const rate = toRate / fromRate;
  const major = amountMinor / 10 ** currencyExponent(from);
  return { amountMinor: Math.round(major * rate * 10 ** currencyExponent(to)), rate };
};
