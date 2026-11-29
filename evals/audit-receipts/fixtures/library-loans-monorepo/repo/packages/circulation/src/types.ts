// The shapes shared by the desk app and the worker. Dates are library-local calendar dates
// ("2026-03-10"); instants are ISO 8601 strings in UTC. See docs/adr/0004-library-local-dates.md.

export type CalendarDate = string;
export type Instant = string;

export type Material = "book" | "dvd" | "magazine" | "kit";
export type MemberCategory = "adult" | "child";

export type Member = {
  id: number;
  libraryId: number;
  cardNumber: string;
  givenName: string;
  familyName: string;
  email: string | null;
  phone: string | null;
  /** How the patron wants to hear from us, as chosen at the desk. */
  notifyBy: string;
  category: MemberCategory;
  cardExpiresOn: CalendarDate;
};

export type Loan = {
  id: number;
  itemId: number;
  memberId: number | null;
  libraryId: number;
  branchId: number;
  checkedOutOn: CalendarDate;
  dueOn: CalendarDate;
  returnedOn: CalendarDate | null;
  status: "out" | "returned" | "lost";
};

export type HoldStatus = "waiting" | "ready" | "collected" | "expired" | "cancelled";

export type Hold = {
  id: number;
  titleId: number;
  memberId: number;
  libraryId: number;
  pickupBranchId: number;
  placedAt: Instant;
  status: HoldStatus;
  readyOn: CalendarDate | null;
  pickupBy: CalendarDate | null;
};

export type NoticeKind = "hold-ready" | "overdue" | "lost-billed";

export type HoldReadyPayload = {
  holdId: number;
  title: string;
  branch: string;
  pickupBy: CalendarDate;
};

export type OverduePayload = {
  title: string;
  dueOn: CalendarDate;
  owedCents: number;
};

export type LostBilledPayload = {
  title: string;
  amountCents: number;
};

export type NoticePayload = HoldReadyPayload | OverduePayload | LostBilledPayload;
