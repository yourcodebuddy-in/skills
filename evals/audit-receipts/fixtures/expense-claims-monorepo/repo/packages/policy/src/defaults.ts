import type { Policy } from "./types.ts";

export const defaultPolicy: Readonly<Policy> = Object.freeze({
  currency: "EUR",
  timeZone: "UTC",
  dailyLimitsMinor: { meals: 6000, lodging: 25_000 },
  receiptRequiredOverMinor: 2500,
  secondApprovalFromMinor: 500_000,
  maxAgeDays: 90,
});

/** The default policy with a company's own settings on top. */
export const resolvePolicy = (overrides: Partial<Policy> = {}): Policy => ({
  ...defaultPolicy,
  ...overrides,
  dailyLimitsMinor: { ...defaultPolicy.dailyLimitsMinor, ...overrides.dailyLimitsMinor },
});
