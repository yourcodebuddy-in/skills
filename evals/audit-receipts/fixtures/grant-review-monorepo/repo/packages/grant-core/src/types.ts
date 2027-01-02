export type FoundationId = string;
export type CycleId = string;
export type ApplicationId = string;
export type ReviewerId = string;

export interface RubricCriterion {
  id: string;
  label: string;
  weightBps: number;
  maxScore: number;
}

export interface CriterionScore {
  criterionId: string;
  score: number;
}

export interface ReviewScore {
  applicationId: ApplicationId;
  reviewerId: ReviewerId;
  revision: number;
  overallScore: number;
  criteria: CriterionScore[];
  comment: string;
  submittedAt: string;
}

export interface ConflictDeclaration {
  reviewerId: ReviewerId;
  organizationId?: string;
  ein?: string;
  reason: string;
}

export interface GrantApplication {
  id: ApplicationId;
  foundationId: FoundationId;
  cycleId: CycleId;
  organizationId: string;
  organizationName: string;
  applicantEin: string;
  title: string;
  programArea: string;
  requestedAmountCents: number;
  submittedAt: string;
  status: "submitted" | "under_review" | "committee" | "awarded" | "declined";
}

export interface GrantCycle {
  id: CycleId;
  foundationId: FoundationId;
  name: string;
  budgetCents: number;
  opensAt: string;
  closesAt: string;
  status: "open" | "review" | "closed";
}

export interface TrancheScheduleItem {
  trancheIndex: number;
  amountCents: number;
  scheduledDate: string;
}

export interface QuorumEvaluation {
  ready: boolean;
  scoreCount: number;
  spread: number;
  reason: string;
}

export interface RankedApplication {
  applicationId: ApplicationId;
  organizationName: string;
  title: string;
  requestedAmountCents: number;
  averageScore: number;
  reviewCount: number;
  percentile: number;
  rank: number;
}

export interface ReviewPacket {
  foundationId: FoundationId;
  cycleId: CycleId;
  cycleName: string;
  deadlineDate: string;
  applications: GrantApplication[];
  assignments: Array<{ applicationId: ApplicationId; reviewerId: ReviewerId }>;
  conflicts: ConflictDeclaration[];
  scores: ReviewScore[];
}

export interface PacketFormatter {
  format: string;
  render(packet: ReviewPacket): string;
}
