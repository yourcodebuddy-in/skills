import assert from "node:assert/strict";
import test from "node:test";
import {
  buildReviewScore, computeWeightedRubricScore, describeScoreBand,
  evaluateQuorum, rankCycleApplications, summarizeApplicationScores,
} from "../src/index.ts";
import type { GrantApplication, ReviewScore } from "../src/index.ts";

test("computes weighted rubric score and selects latest revisions", () => {
  assert.equal(
    computeWeightedRubricScore([
      { criterionId: "impact", score: 90 },
      { criterionId: "feasibility", score: 80 },
      { criterionId: "stewardship", score: 75 },
      { criterionId: "equity", score: 100 },
    ]),
    85,
  );
  const scores: ReviewScore[] = [
    buildReviewScore("app_1", "rev_1", 1, [
      { criterionId: "impact", score: 60 }, { criterionId: "feasibility", score: 60 },
      { criterionId: "stewardship", score: 60 }, { criterionId: "equity", score: 60 },
    ], "Initial", "2026-04-01T12:00:00Z"),
    buildReviewScore("app_1", "rev_1", 2, [
      { criterionId: "impact", score: 90 }, { criterionId: "feasibility", score: 80 },
      { criterionId: "stewardship", score: 80 }, { criterionId: "equity", score: 90 },
    ], "Calibrated", "2026-04-03T12:00:00Z"),
  ];
  const summary = summarizeApplicationScores("app_1", scores);
  assert.equal(summary.count, 1);
  assert.equal(summary.average, 85);
  assert.equal(describeScoreBand(summary), "priority");
});

test("evaluates quorum count and spread and ranks cycle applications", () => {
  const apps: GrantApplication[] = [
    {
      id: "app_a", foundationId: "fnd_1", cycleId: "cyc_1", organizationId: "org_a",
      organizationName: "Org A", applicantEin: "11-1111111", title: "Project A",
      programArea: "education", requestedAmountCents: 1_000_000,
      submittedAt: "2026-03-01T12:00:00Z", status: "under_review",
    },
    {
      id: "app_b", foundationId: "fnd_1", cycleId: "cyc_1", organizationId: "org_b",
      organizationName: "Org B", applicantEin: "22-2222222", title: "Project B",
      programArea: "health", requestedAmountCents: 2_000_000,
      submittedAt: "2026-03-02T12:00:00Z", status: "under_review",
    },
  ];
  const scores: ReviewScore[] = [
    { applicationId: "app_a", reviewerId: "r1", revision: 1, overallScore: 88, criteria: [], comment: "", submittedAt: "2026-03-05T12:00:00Z" },
    { applicationId: "app_a", reviewerId: "r2", revision: 1, overallScore: 84, criteria: [], comment: "", submittedAt: "2026-03-06T12:00:00Z" },
    { applicationId: "app_a", reviewerId: "r3", revision: 1, overallScore: 80, criteria: [], comment: "", submittedAt: "2026-03-07T12:00:00Z" },
    { applicationId: "app_b", reviewerId: "r1", revision: 1, overallScore: 92, criteria: [], comment: "", submittedAt: "2026-03-05T12:00:00Z" },
    { applicationId: "app_b", reviewerId: "r2", revision: 1, overallScore: 55, criteria: [], comment: "", submittedAt: "2026-03-06T12:00:00Z" },
    { applicationId: "app_b", reviewerId: "r3", revision: 1, overallScore: 70, criteria: [], comment: "", submittedAt: "2026-03-07T12:00:00Z" },
  ];
  assert.equal(evaluateQuorum("app_a", scores).ready, true);
  assert.equal(evaluateQuorum("app_b", scores).ready, false);
  const ranked = rankCycleApplications(apps, scores);
  assert.equal(ranked[0].applicationId, "app_a");
  assert.equal(ranked[0].rank, 1);
});
