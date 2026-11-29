// Builders for the shared shapes, with values that pass every rule unless a test overrides them.
import type { BranchCalendar } from "./calendar.ts";
import type { Hold, Loan, Member } from "./types.ts";

export const aMember = (overrides: Partial<Member> = {}): Member => ({
  id: 1,
  libraryId: 1,
  cardNumber: "21000000000017",
  givenName: "Ada",
  familyName: "Okafor",
  email: "ada@example.org",
  phone: null,
  notifyBy: "email",
  category: "adult",
  cardExpiresOn: "2030-01-01",
  ...overrides,
});

export const aLoan = (overrides: Partial<Loan> = {}): Loan => ({
  id: 1,
  itemId: 1,
  memberId: 1,
  libraryId: 1,
  branchId: 1,
  checkedOutOn: "2026-03-02",
  dueOn: "2026-03-23",
  returnedOn: null,
  status: "out",
  ...overrides,
});

export const aHold = (overrides: Partial<Hold> = {}): Hold => ({
  id: 1,
  titleId: 1,
  memberId: 1,
  libraryId: 1,
  pickupBranchId: 1,
  placedAt: "2026-03-01T15:00:00.000Z",
  status: "waiting",
  readyOn: null,
  pickupBy: null,
  ...overrides,
});

/** Closed on Sundays, as most branches are. */
export const aCalendar = (overrides: Partial<BranchCalendar> = {}): BranchCalendar => ({
  closedWeekdays: [0],
  closures: [],
  ...overrides,
});
