import { BASIS_POINTS_TOTAL, assertValidBasisPoints } from "./money.ts";
import type { ScoreSummary } from "./scoring.ts";
import type { CriterionScore, RubricCriterion } from "./types.ts";

export const DEFAULT_RUBRIC: readonly RubricCriterion[] = Object.freeze([
  { id: "impact", label: "Community Impact", weightBps: 4000, maxScore: 100 },
  { id: "feasibility", label: "Execution Feasibility", weightBps: 3000, maxScore: 100 },
  { id: "stewardship", label: "Financial Stewardship", weightBps: 2000, maxScore: 100 },
  { id: "equity", label: "Access & Equity", weightBps: 1000, maxScore: 100 },
]);

export function validateRubricWeights(rubric: readonly RubricCriterion[]): void {
  if (rubric.length === 0) throw new RangeError("Rubric must define at least one criterion");
  let totalBps = 0;
  for (const criterion of rubric) {
    assertValidBasisPoints(criterion.weightBps, `criterion ${criterion.id} weightBps`);
    if (!Number.isSafeInteger(criterion.maxScore) || criterion.maxScore <= 0) {
      throw new RangeError(`criterion ${criterion.id} maxScore must be a positive integer`);
    }
    totalBps += criterion.weightBps;
  }
  if (totalBps !== BASIS_POINTS_TOTAL) {
    throw new RangeError(`Rubric weights must sum to ${BASIS_POINTS_TOTAL}, got ${totalBps}`);
  }
}

export function validateCriterionScore(
  entry: CriterionScore,
  rubric: readonly RubricCriterion[],
): RubricCriterion {
  const criterion = rubric.find((c) => c.id === entry.criterionId);
  if (!criterion) throw new RangeError(`Unknown rubric criterion: ${entry.criterionId}`);
  if (!Number.isFinite(entry.score) || entry.score < 0 || entry.score > criterion.maxScore) {
    throw new RangeError(`Score for ${entry.criterionId} must be between 0 and ${criterion.maxScore}`);
  }
  return criterion;
}

export function computeWeightedRubricScore(
  entries: readonly CriterionScore[],
  rubric: readonly RubricCriterion[] = DEFAULT_RUBRIC,
): number {
  validateRubricWeights(rubric);
  const byId = new Map<string, CriterionScore>();
  for (const entry of entries) {
    validateCriterionScore(entry, rubric);
    byId.set(entry.criterionId, entry);
  }
  let weighted = 0;
  for (const criterion of rubric) {
    const entry = byId.get(criterion.id);
    if (!entry) throw new RangeError(`Missing score for rubric criterion: ${criterion.id}`);
    weighted += Math.round((entry.score * 100) / criterion.maxScore) * criterion.weightBps;
  }
  return Math.round(weighted / BASIS_POINTS_TOTAL);
}

export function describeScoreBand(summary: ScoreSummary): string {
  if (summary.count === 0) return "unscored";
  if (summary.average >= 85) return "priority";
  if (summary.average >= 70) return "competitive";
  return "below_threshold";
}
