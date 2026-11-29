import { percentOf } from "./percent.ts";
import type { Category, ScoredItem } from "./types.ts";

/**
 * The weighted average percentage of a student's graded work. Categories with no graded
 * work yet are left out and the other weights are scaled up to fill (ADR 0002).
 * Returns null when nothing has been graded.
 */
export const weightedAverage = (items: readonly ScoredItem[], categories: readonly Category[]): number | null => {
  let weighted = 0;
  let usedWeight = 0;
  for (const category of categories) {
    let points = 0;
    let maxPoints = 0;
    for (const item of items) {
      if (item.category === category.name && item.points !== null) {
        points += item.points;
        maxPoints += item.maxPoints;
      }
    }
    if (maxPoints === 0) {
      continue;
    }
    weighted += percentOf(points, maxPoints) * category.weight;
    usedWeight += category.weight;
  }
  return usedWeight === 0 ? null : weighted / usedWeight;
};
