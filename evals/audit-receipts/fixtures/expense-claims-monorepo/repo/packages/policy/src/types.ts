import type { ClaimEvaluation } from "./evaluate.ts";

/** An ISO 4217 code from SUPPORTED_CURRENCIES, such as "EUR". */
export type CurrencyCode = string;

export type Category = "travel" | "meals" | "lodging" | "mileage" | "equipment" | "other";

export const CATEGORIES: readonly Category[] = ["travel", "meals", "lodging", "mileage", "equipment", "other"];

export type ClaimStatus = "draft" | "submitted" | "approved" | "rejected" | "paid" | "deleted";

/** One expense, as the employee entered it. */
export interface ExpenseLine {
  /** The day the expense was incurred, YYYY-MM-DD. */
  date: string;
  category: Category;
  description: string;
  /** In the minor unit of `currency`. */
  amountMinor: number;
  currency: CurrencyCode;
  /** Set once a receipt is attached. */
  receiptId?: number | null;
}

export interface Policy {
  /** The company currency. Totals and limits are in this currency. */
  currency: CurrencyCode;
  /** The company's IANA time zone, such as "Europe/Berlin". */
  timeZone: string;
  /** Most that may be spent per day in a category, in minor units. Categories not listed have no limit. */
  dailyLimitsMinor: Partial<Record<Category, number>>;
  /** Lines above this amount need a receipt. */
  receiptRequiredOverMinor: number;
  /** Claims whose total is at least this need a second approval. */
  secondApprovalFromMinor: number;
  /** Expenses older than this many days can't be claimed. */
  maxAgeDays: number;
}

/** What the CLI sends to create a draft claim. */
export interface ClaimPayload {
  title: string;
  lines: ExpenseLine[];
}

/** A claim as the API lists it. */
export interface ClaimSummary {
  id: number;
  number: string;
  employeeId: number;
  employeeName: string;
  title: string;
  status: ClaimStatus;
  /** In the minor unit of `currency`, after removed lines. 0 until the claim is submitted. */
  totalMinor: number;
  currency: CurrencyCode;
  /** When the claim was submitted, in milliseconds since the Unix epoch, or null for drafts. */
  submittedAt: number | null;
  approvals: number;
  approvalsRequired: number;
}

/** The result of submitting a claim, as the API returns it. */
export interface SubmitResult {
  claim: ClaimSummary;
  evaluation: ClaimEvaluation;
}
