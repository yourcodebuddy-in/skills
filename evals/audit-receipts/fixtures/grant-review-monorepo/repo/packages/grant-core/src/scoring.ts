import { computeWeightedRubricScore, DEFAULT_RUBRIC } from "./rubric.ts";
import type { CriterionScore, ReviewScore, RubricCriterion } from "./types.ts";

export interface ScoreSummary {
  applicationId: string;
  count: number;
  average: number;
  min: number;
  max: number;
  spread: number;
}

export function selectLatestReviewerScores(scores: readonly ReviewScore[]): ReviewScore[] {
  const latestByKey = new Map<string, ReviewScore>();
  for (const score of scores) {
    const key = `${score.applicationId}::${score.reviewerId}`;
    const existing = latestByKey.get(key);
    if (!existing || score.revision > existing.revision) latestByKey.set(key, score);
  }
  return Array.from(latestByKey.values());
}

export function computeScoreSpread(values: readonly number[]): number {
  if (values.length <= 1) return 0;
  let min = values[0];
  let max = values[0];
  for (let i = 1; i < values.length; i += 1) {
    if (values[i] < min) min = values[i];
    if (values[i] > max) max = values[i];
  }
  return max - min;
}

export function summarizeApplicationScores(
  applicationId: string,
  scores: readonly ReviewScore[],
): ScoreSummary {
  const latest = selectLatestReviewerScores(scores).filter((s) => s.applicationId === applicationId);
  if (latest.length === 0) {
    return { applicationId, count: 0, average: 0, min: 0, max: 0, spread: 0 };
  }
  let sum = 0;
  let min = latest[0].overallScore;
  let max = latest[0].overallScore;
  for (const item of latest) {
    sum += item.overallScore;
    if (item.overallScore < min) min = item.overallScore;
    if (item.overallScore > max) max = item.overallScore;
  }
  return {
    applicationId,
    count: latest.length,
    average: Math.round((sum / latest.length) * 100) / 100,
    min,
    max,
    spread: max - min,
  };
}

export function buildReviewScore(
  applicationId: string,
  reviewerId: string,
  revision: number,
  criteria: readonly CriterionScore[],
  comment: string,
  submittedAt: string,
  rubric: readonly RubricCriterion[] = DEFAULT_RUBRIC,
): ReviewScore {
  return {
    applicationId,
    reviewerId,
    revision,
    overallScore: computeWeightedRubricScore(criteria, rubric),
    criteria: [...criteria],
    comment,
    submittedAt,
  };
}
