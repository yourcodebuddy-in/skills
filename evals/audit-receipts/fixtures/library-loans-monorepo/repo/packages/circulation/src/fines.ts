import { openDaysBetween } from "./calendar.ts";
import type { BranchCalendar } from "./calendar.ts";
import { LOAN_RULES, LOST_PROCESSING_CENTS } from "./policy.ts";
import type { CalendarDate, Material } from "./types.ts";

const AMOUNT = /^\s*\$?(\d{1,6})(?:\.(\d{1,2}))?\s*$/;

/**
 * The fine for an item returned late, in cents. Only days the branch was open count
 * (docs/adr/0003-fines-count-open-days.md), and no fine exceeds the material's cap.
 */
export const overdueFine = (
  dueOn: CalendarDate,
  returnedOn: CalendarDate,
  material: Material,
  calendar: BranchCalendar,
): number => {
  if (returnedOn <= dueOn) {
    return 0;
  }
  const rule = LOAN_RULES[material];
  return Math.min(openDaysBetween(dueOn, returnedOn, calendar) * rule.dailyFineCents, rule.maxFineCents);
};

/** What we bill for an item that is never returned: its replacement cost plus processing. */
export const lostItemCharge = (replacementCents: number | null): number => {
  if (replacementCents === null) {
    throw new RangeError("item has no replacement cost recorded");
  }
  return replacementCents + LOST_PROCESSING_CENTS;
};

/** Parses an amount typed by staff, such as "4.10" or "$12", into cents. */
export const parseCents = (input: string): number => {
  const match = AMOUNT.exec(input);
  if (!match) {
    throw new RangeError(`"${input}" is not an amount such as 4.10`);
  }
  const [, whole, fraction = "0"] = match;
  return Number(whole) * 100 + Number(fraction.padEnd(2, "0"));
};
