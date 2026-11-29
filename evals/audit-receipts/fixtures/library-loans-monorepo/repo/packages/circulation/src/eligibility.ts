import { FINE_BLOCK_CENTS, LOAN_LIMITS } from "./policy.ts";
import type { CalendarDate, Member } from "./types.ts";

export type Refusal = "card-expired" | "fines-owed" | "loan-limit";

export type EligibilityInput = {
  member: Pick<Member, "category" | "cardExpiresOn">;
  owedCents: number;
  openLoans: number;
  today: CalendarDate;
};

export type Eligibility = {
  allowed: boolean;
  reasons: Refusal[];
};

export const checkEligibility = ({ member, owedCents, openLoans, today }: EligibilityInput): Eligibility => {
  const reasons: Refusal[] = [];
  if (member.cardExpiresOn < today) {
    reasons.push("card-expired");
  }
  if (owedCents >= FINE_BLOCK_CENTS) {
    reasons.push("fines-owed");
  }
  if (openLoans >= LOAN_LIMITS[member.category]) {
    reasons.push("loan-limit");
  }
  return { allowed: reasons.length === 0, reasons };
};
