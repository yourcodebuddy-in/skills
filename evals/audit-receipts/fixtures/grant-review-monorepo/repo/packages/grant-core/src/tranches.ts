import { assertNonNegativeIntegerCents, assertValidBasisPoints, BASIS_POINTS_TOTAL } from "./money.ts";
import type { TrancheScheduleItem } from "./types.ts";

export function splitAwardTranches(
  totalCents: number,
  trancheCount: number,
  scheduledDates: readonly string[],
): TrancheScheduleItem[] {
  assertNonNegativeIntegerCents(totalCents, "totalCents");
  if (!Number.isSafeInteger(trancheCount) || trancheCount < 1) {
    throw new RangeError("trancheCount must be a positive integer");
  }
  if (scheduledDates.length !== trancheCount) {
    throw new RangeError(`scheduledDates length (${scheduledDates.length}) must equal trancheCount (${trancheCount})`);
  }
  const base = Math.floor(totalCents / trancheCount);
  const remainder = totalCents % trancheCount;
  return scheduledDates.map((scheduledDate, i) => ({
    trancheIndex: i + 1,
    amountCents: base + (i < remainder ? 1 : 0),
    scheduledDate,
  }));
}

export function splitWeightedTranches(
  totalCents: number,
  weightsBps: readonly number[],
  scheduledDates: readonly string[],
): TrancheScheduleItem[] {
  assertNonNegativeIntegerCents(totalCents, "totalCents");
  if (weightsBps.length === 0 || weightsBps.length !== scheduledDates.length) {
    throw new RangeError("weightsBps and scheduledDates must have the same non-empty length");
  }
  let weightSum = 0;
  for (const bps of weightsBps) {
    assertValidBasisPoints(bps, "tranche weightBps");
    weightSum += bps;
  }
  if (weightSum !== BASIS_POINTS_TOTAL) {
    throw new RangeError(`tranche weights must sum to ${BASIS_POINTS_TOTAL}, got ${weightSum}`);
  }
  const shares = weightsBps.map((bps) => Math.floor((totalCents * bps) / BASIS_POINTS_TOTAL));
  let remainder = totalCents - shares.reduce((acc, s) => acc + s, 0);
  return shares.map((share, i) => {
    const bump = remainder > 0 ? 1 : 0;
    if (remainder > 0) remainder -= 1;
    return { trancheIndex: i + 1, amountCents: share + bump, scheduledDate: scheduledDates[i] };
  });
}
