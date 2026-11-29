import type { LatePolicy } from "./types.ts";

const DAY_MS = 24 * 60 * 60 * 1000;
const MINUTE_MS = 60 * 1000;

export const DEFAULT_LATE_POLICY: LatePolicy = { perDayPercent: 10, maxPercent: 50, graceMinutes: 15 };

/** Whole days late, counting any part of a day as a day, after the grace period. */
export const daysLate = (dueAt: string, submittedAt: string, graceMinutes = 0): number => {
  const overdue = Date.parse(submittedAt) - Date.parse(dueAt) - graceMinutes * MINUTE_MS;
  if (overdue <= 0) {
    return 0;
  }
  return Math.ceil(overdue / DAY_MS);
};

/** The penalty, as a percentage of the points awarded, for work handed in at `submittedAt`. */
export const latePenaltyPercent = (dueAt: string, submittedAt: string, policy: LatePolicy = DEFAULT_LATE_POLICY): number =>
  Math.min(policy.maxPercent, daysLate(dueAt, submittedAt, policy.graceMinutes) * policy.perDayPercent);

/** Points after a penalty, to two decimal places. */
export const applyLatePenalty = (points: number, penaltyPercent: number): number =>
  Math.round(points * (100 - penaltyPercent)) / 100;
