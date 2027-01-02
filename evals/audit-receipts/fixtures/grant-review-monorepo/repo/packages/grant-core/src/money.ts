export const BASIS_POINTS_TOTAL = 10_000;

export function assertNonNegativeIntegerCents(value: number, label: string): void {
  if (!Number.isSafeInteger(value) || value < 0) {
    throw new RangeError(`${label} must be a non-negative integer number of cents`);
  }
}

export function assertValidBasisPoints(bps: number, label: string): void {
  if (!Number.isSafeInteger(bps) || bps < 0 || bps > BASIS_POINTS_TOTAL) {
    throw new RangeError(`${label} must be an integer between 0 and ${BASIS_POINTS_TOTAL}`);
  }
}

export function computeBpsShareCents(amountCents: number, bps: number): number {
  assertNonNegativeIntegerCents(amountCents, "amountCents");
  assertValidBasisPoints(bps, "bps");
  return Math.floor((amountCents * bps) / BASIS_POINTS_TOTAL);
}

export function parseUsdToCents(input: string): number {
  const trimmed = input.trim().replace(/^\$/, "").replace(/,/g, "");
  const match = /^(\d+)(?:\.(\d{1,2}))?$/.exec(trimmed);
  if (!match) {
    throw new RangeError(`Invalid USD amount: "${input}"`);
  }
  const dollars = Number(match[1]);
  const centsPart = (match[2] ?? "").padEnd(2, "0");
  const total = dollars * 100 + Number(centsPart);
  assertNonNegativeIntegerCents(total, "parsed amount");
  return total;
}

export function formatUsdCents(cents: number): string {
  assertNonNegativeIntegerCents(cents, "cents");
  const dollars = Math.floor(cents / 100);
  const rem = cents % 100;
  return `$${dollars.toLocaleString("en-US")}.${String(rem).padStart(2, "0")}`;
}

export function remainingCycleBudgetCents(budgetCents: number, allocatedCents: number): number {
  assertNonNegativeIntegerCents(budgetCents, "budgetCents");
  assertNonNegativeIntegerCents(allocatedCents, "allocatedCents");
  return budgetCents - allocatedCents;
}
