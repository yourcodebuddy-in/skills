const HOUR_MS = 3_600_000;

/**
 * How long to wait before attempt `attempts + 1`: doubles with each attempt from `baseMs`,
 * never more than `maxMs`, with up to 20% random jitter so jobs that failed together
 * don't all retry at the same moment.
 */
export const retryDelayMs = (attempts: number, baseMs: number, maxMs = 6 * HOUR_MS, random: () => number = Math.random): number => {
  const exponential = baseMs * 2 ** Math.max(0, attempts - 1);
  const capped = Math.min(exponential, maxMs);
  return Math.round(capped * (1 - 0.2 * random()));
};
