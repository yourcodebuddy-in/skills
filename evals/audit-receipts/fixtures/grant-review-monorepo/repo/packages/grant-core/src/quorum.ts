import { computeScoreSpread, selectLatestReviewerScores } from "./scoring.ts";
import type { QuorumEvaluation, ReviewScore } from "./types.ts";

export const MIN_QUORUM_REVIEWS = 3;
export const MAX_COMMITTEE_SPREAD = 25;

export function evaluateQuorum(
  applicationId: string,
  scores: readonly ReviewScore[],
  options: { minReviews?: number; maxSpread?: number } = {},
): QuorumEvaluation {
  const minReviews = options.minReviews ?? MIN_QUORUM_REVIEWS;
  const maxSpread = options.maxSpread ?? MAX_COMMITTEE_SPREAD;

  const latest = selectLatestReviewerScores(scores).filter(
    (s) => s.applicationId === applicationId,
  );
  const values = latest.map((s) => s.overallScore);
  const spread = computeScoreSpread(values);

  if (values.length < minReviews) {
    return {
      ready: false,
      scoreCount: values.length,
      spread,
      reason: `Needs ${minReviews - values.length} more reviewer score(s) to reach quorum (${values.length}/${minReviews})`,
    };
  }

  if (spread > maxSpread) {
    return {
      ready: false,
      scoreCount: values.length,
      spread,
      reason: `Score spread (${spread}) exceeds ${maxSpread}-point threshold; route to tiebreaker review`,
    };
  }

  return {
    ready: true,
    scoreCount: values.length,
    spread,
    reason: "Quorum met for committee deliberation",
  };
}
