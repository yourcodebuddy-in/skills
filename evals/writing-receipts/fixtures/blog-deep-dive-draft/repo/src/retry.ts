// src/retry.ts — Fixed-delay storm vs. jittered retry budget
export const RETRY_BEFORE = { maxRetries: 6, delayMs: 200, jitter: false };

export const RETRY_AFTER = {
  maxRetries: 3,
  baseDelayMs: 250,
  maxDelayMs: 2_000,
  jitter: "full",
  retryBudgetRatio: 0.15,
};
