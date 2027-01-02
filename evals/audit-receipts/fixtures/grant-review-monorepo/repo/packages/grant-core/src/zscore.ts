import type { ReviewScore } from "./types.ts";

export interface ReviewerCalibrationStats {
  reviewerId: string;
  mean: number;
  stdDev: number;
  sampleSize: number;
}

export function calibratePanelistBias(scores: readonly ReviewScore[]): ReviewerCalibrationStats[] {
  const grouped = new Map<string, number[]>();
  for (const score of scores) {
    const list = grouped.get(score.reviewerId) ?? [];
    list.push(score.overallScore);
    grouped.set(score.reviewerId, list);
  }
  const results: ReviewerCalibrationStats[] = [];
  for (const [reviewerId, values] of grouped.entries()) {
    const mean = values.reduce((acc, v) => acc + v, 0) / values.length;
    const variance = values.reduce((acc, v) => acc + (v - mean) * (v - mean), 0) / values.length;
    results.push({
      reviewerId,
      mean: Math.round(mean * 100) / 100,
      stdDev: Math.round(Math.sqrt(variance) * 100) / 100,
      sampleSize: values.length,
    });
  }
  return results;
}

export function computeReviewerZScores(scores: readonly ReviewScore[]) {
  const byReviewer = new Map(calibratePanelistBias(scores).map((s) => [s.reviewerId, s]));
  return scores.map((score) => {
    const stat = byReviewer.get(score.reviewerId);
    const zScore =
      !stat || stat.stdDev === 0 ? 0 : Math.round(((score.overallScore - stat.mean) / stat.stdDev) * 1000) / 1000;
    return { applicationId: score.applicationId, reviewerId: score.reviewerId, zScore };
  });
}
