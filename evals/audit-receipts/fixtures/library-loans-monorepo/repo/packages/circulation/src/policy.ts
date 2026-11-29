import { nextOpenDay } from "./calendar.ts";
import type { BranchCalendar } from "./calendar.ts";
import { addDays } from "./dates.ts";
import type { CalendarDate, Material, MemberCategory } from "./types.ts";

export type LoanRule = {
  loanDays: number;
  dailyFineCents: number;
  maxFineCents: number;
};

export const LOAN_RULES: Readonly<Record<Material, LoanRule>> = {
  book: { loanDays: 21, dailyFineCents: 25, maxFineCents: 500 },
  dvd: { loanDays: 7, dailyFineCents: 100, maxFineCents: 1000 },
  magazine: { loanDays: 7, dailyFineCents: 10, maxFineCents: 200 },
  kit: { loanDays: 14, dailyFineCents: 50, maxFineCents: 1000 },
};

export const LOAN_LIMITS: Readonly<Record<MemberCategory, number>> = {
  adult: 30,
  child: 15,
};

/** A patron who owes this much or more can't borrow until they pay some of it. */
export const FINE_BLOCK_CENTS = 1000;

export const HOLD_SHELF_DAYS = 7;

export const LOST_AFTER_DAYS = 28;

export const LOST_PROCESSING_CENTS = 500;

export const dueDate = (checkedOutOn: CalendarDate, material: Material, calendar: BranchCalendar): CalendarDate =>
  nextOpenDay(addDays(checkedOutOn, LOAN_RULES[material].loanDays), calendar);
