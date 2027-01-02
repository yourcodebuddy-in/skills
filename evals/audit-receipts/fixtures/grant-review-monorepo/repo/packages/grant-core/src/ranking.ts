import type { GrantApplication, RankedApplication, ReviewScore } from "./types.ts";

function computeAppAverage(applicationId: string, scores: readonly ReviewScore[]) {
  const appScores = scores.filter((s) => s.applicationId === applicationId);
  const latestByReviewer = new Map<string, ReviewScore>();
  for (const score of appScores) {
    const prev = latestByReviewer.get(score.reviewerId);
    if (!prev || score.revision > prev.revision) latestByReviewer.set(score.reviewerId, score);
  }
  const finalScores = Array.from(latestByReviewer.values());
  if (finalScores.length === 0) return { average: 0, count: 0 };
  const total = finalScores.reduce((acc, entry) => acc + entry.overallScore, 0);
  return { average: Math.round((total / finalScores.length) * 100) / 100, count: finalScores.length };
}

export function rankCycleApplications(
  applications: readonly GrantApplication[],
  scores: readonly ReviewScore[],
): RankedApplication[] {
  const scored = applications.map((app) => {
    const stats = computeAppAverage(app.id, scores);
    return {
      applicationId: app.id,
      organizationName: app.organizationName,
      title: app.title,
      requestedAmountCents: app.requestedAmountCents,
      averageScore: stats.average,
      reviewCount: stats.count,
    };
  });

  const withPercentiles = scored.map((entry) => {
    const lowerOrEqual = scored.filter((other) => other.averageScore <= entry.averageScore).length;
    const percentile = scored.length === 0 ? 0 : Math.round((lowerOrEqual / scored.length) * 100);
    return { ...entry, percentile };
  });

  withPercentiles.sort((a, b) => {
    if (b.averageScore !== a.averageScore) return b.averageScore - a.averageScore;
    if (b.reviewCount !== a.reviewCount) return b.reviewCount - a.reviewCount;
    return a.applicationId.localeCompare(b.applicationId);
  });

  return withPercentiles.map((entry, idx) => ({ ...entry, rank: idx + 1 }));
}
