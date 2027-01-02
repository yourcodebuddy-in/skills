import type { DatabaseSync } from "node:sqlite";
import type { ConflictDeclaration, CriterionScore, ReviewScore } from "@grant-review/core";

interface ScoreRow {
  application_id: string;
  reviewer_id: string;
  revision: number;
  overall_score: number;
  criteria_json: string;
  comment: string;
  submitted_at: string;
}

function mapScoreRow(row: ScoreRow): ReviewScore {
  return {
    applicationId: row.application_id,
    reviewerId: row.reviewer_id,
    revision: row.revision,
    overallScore: row.overall_score,
    criteria: JSON.parse(row.criteria_json) as CriterionScore[],
    comment: row.comment,
    submittedAt: row.submitted_at,
  };
}

export function getReviewerConflicts(
  db: DatabaseSync,
  foundationId: string,
  reviewerId: string,
): ConflictDeclaration[] {
  const rows = db
    .prepare(`SELECT reviewer_id, organization_id, ein, reason FROM reviewer_conflicts WHERE foundation_id = ? AND reviewer_id = ?`)
    .all(foundationId, reviewerId) as unknown as Array<{
    reviewer_id: string;
    organization_id: string | null;
    ein: string | null;
    reason: string;
  }>;
  return rows.map((row) => ({
    reviewerId: row.reviewer_id,
    organizationId: row.organization_id ?? undefined,
    ein: row.ein ?? undefined,
    reason: row.reason,
  }));
}

export function appendScoreRevision(db: DatabaseSync, score: Omit<ReviewScore, "revision">): ReviewScore {
  const current = db
    .prepare(`SELECT MAX(revision) AS max_rev FROM review_scores WHERE application_id = ? AND reviewer_id = ?`)
    .get(score.applicationId, score.reviewerId) as { max_rev: number | null };
  const nextRevision = (current?.max_rev ?? 0) + 1;

  db.prepare(
    `INSERT INTO review_scores (application_id, reviewer_id, revision, overall_score, criteria_json, comment, submitted_at)
     VALUES (?, ?, ?, ?, ?, ?, ?)`,
  ).run(
    score.applicationId, score.reviewerId, nextRevision, score.overallScore,
    JSON.stringify(score.criteria), score.comment, score.submittedAt,
  );
  return { ...score, revision: nextRevision };
}

export function getLatestScoresForApplication(db: DatabaseSync, applicationId: string): ReviewScore[] {
  const rows = db
    .prepare(
      `SELECT s.application_id, s.reviewer_id, s.revision, s.overall_score,
              s.criteria_json, s.comment, s.submitted_at
       FROM review_scores s
       INNER JOIN (
         SELECT application_id, reviewer_id, MAX(revision) AS max_rev
         FROM review_scores WHERE application_id = ?
         GROUP BY application_id, reviewer_id
       ) latest ON s.application_id = latest.application_id
         AND s.reviewer_id = latest.reviewer_id AND s.revision = latest.max_rev
       ORDER BY s.reviewer_id ASC`,
    )
    .all(applicationId) as unknown as ScoreRow[];
  return rows.map(mapScoreRow);
}

export function getAllScoreRevisionsForApplication(db: DatabaseSync, applicationId: string): ReviewScore[] {
  const rows = db
    .prepare(
      `SELECT application_id, reviewer_id, revision, overall_score, criteria_json, comment, submitted_at
       FROM review_scores WHERE application_id = ? ORDER BY reviewer_id ASC, revision ASC`,
    )
    .all(applicationId) as unknown as ScoreRow[];
  return rows.map(mapScoreRow);
}
