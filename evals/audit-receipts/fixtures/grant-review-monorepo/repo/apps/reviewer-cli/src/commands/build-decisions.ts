import { readFileSync } from "node:fs";
import { assertNonNegativeIntegerCents, evaluateQuorum, rankCycleApplications } from "@grant-review/core";
import type { ReviewPacket } from "@grant-review/core";

export type CliRecommendation = "fund" | "decline" | "waitlist";

export interface CliCommitteeDecision {
  applicationId: string;
  recommendation: CliRecommendation;
  awardCents: number;
  rationale: string;
  averageScore: number;
  reviewCount: number;
}

export interface CliDecisionBatch {
  foundationId: string;
  cycleId: string;
  generatedAt: string;
  budgetCents: number;
  decisions: CliCommitteeDecision[];
}

export function buildDecisionBatch(
  packet: ReviewPacket,
  budgetCents: number,
  generatedAt: string,
  minFundingScore = 75,
): CliDecisionBatch {
  assertNonNegativeIntegerCents(budgetCents, "budgetCents");
  const ranked = rankCycleApplications(packet.applications, packet.scores);
  let remaining = budgetCents;
  const decisions: CliCommitteeDecision[] = [];

  for (const item of ranked) {
    const quorum = evaluateQuorum(item.applicationId, packet.scores);
    if (!quorum.ready) {
      decisions.push({
        applicationId: item.applicationId, recommendation: "waitlist", awardCents: 0,
        rationale: quorum.reason, averageScore: item.averageScore, reviewCount: item.reviewCount,
      });
    } else if (item.averageScore < minFundingScore) {
      decisions.push({
        applicationId: item.applicationId, recommendation: "decline", awardCents: 0,
        rationale: `Average score ${item.averageScore} below cutoff ${minFundingScore}`,
        averageScore: item.averageScore, reviewCount: item.reviewCount,
      });
    } else if (item.requestedAmountCents <= remaining) {
      remaining -= item.requestedAmountCents;
      decisions.push({
        applicationId: item.applicationId, recommendation: "fund", awardCents: item.requestedAmountCents,
        rationale: `Rank #${item.rank} funded within cycle budget`,
        averageScore: item.averageScore, reviewCount: item.reviewCount,
      });
    } else {
      decisions.push({
        applicationId: item.applicationId, recommendation: "waitlist", awardCents: 0,
        rationale: "Eligible score but insufficient remaining cycle budget",
        averageScore: item.averageScore, reviewCount: item.reviewCount,
      });
    }
  }

  return { foundationId: packet.foundationId, cycleId: packet.cycleId, generatedAt, budgetCents, decisions };
}

export function runBuildDecisionsFile(packetPath: string, budgetCents: number, generatedAt: string): string {
  const packet = JSON.parse(readFileSync(packetPath, "utf8")) as ReviewPacket;
  return JSON.stringify(buildDecisionBatch(packet, budgetCents, generatedAt), null, 2) + "\n";
}
