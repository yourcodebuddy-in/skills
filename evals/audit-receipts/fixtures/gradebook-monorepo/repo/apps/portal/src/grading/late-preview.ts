import type { LatePolicy } from "@markbook/scoring";

const DAY = 24 * 60 * 60 * 1000;

export type LatePreview = { daysLate: number; penaltyPercent: number };

/** What a student would lose for handing in now, shown before they submit. */
export const previewLatePenalty = (dueAt: string, now: Date, policy: LatePolicy): LatePreview => {
  const overdue = now.getTime() - Date.parse(dueAt);
  if (overdue <= policy.graceMinutes * 60 * 1000) {
    return { daysLate: 0, penaltyPercent: 0 };
  }
  const days = Math.round(overdue / DAY);
  return { daysLate: days, penaltyPercent: Math.min(policy.maxPercent, days * policy.perDayPercent) };
};
