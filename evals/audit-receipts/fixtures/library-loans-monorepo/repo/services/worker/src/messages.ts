import { formatCents, formatDate } from "@shelfwise/circulation";
import type {
  HoldReadyPayload,
  LostBilledPayload,
  Member,
  NoticeKind,
  NoticePayload,
  OverduePayload,
} from "@shelfwise/circulation";

export type Rendered = { subject: string; body: string; sms: string };

const BORROWING_BLOCKED_CENTS = 500;

const holdReady = (member: Member, payload: HoldReadyPayload): Rendered => ({
  subject: `${payload.title} is ready for you`,
  body: [
    `Hello ${member.givenName},`,
    "",
    `${payload.title} is waiting for you at ${payload.branch}. Please pick it up by ${formatDate(payload.pickupBy)}.`,
  ].join("\n"),
  sms: `${payload.title} is ready at ${payload.branch}. Pick up by ${formatDate(payload.pickupBy)}.`,
});

const overdue = (member: Member, payload: OverduePayload): Rendered => {
  const lines = [
    `Hello ${member.givenName},`,
    "",
    `${payload.title} was due back on ${formatDate(payload.dueOn)}. Fines are charged for each day the branch is open.`,
  ];
  if (payload.owedCents >= BORROWING_BLOCKED_CENTS) {
    lines.push("", `You owe ${formatCents(payload.owedCents)}, so you can't borrow until you pay some of it.`);
  }
  return {
    subject: `${payload.title} is overdue`,
    body: lines.join("\n"),
    sms: `${payload.title} was due ${formatDate(payload.dueOn)}. Please return it.`,
  };
};

const lostBilled = (member: Member, payload: LostBilledPayload): Rendered => ({
  subject: `We've billed you for ${payload.title}`,
  body: [
    `Hello ${member.givenName},`,
    "",
    `${payload.title} is long overdue, so we've charged ${formatCents(payload.amountCents)} to replace it.`,
    "If you return it, we'll take the charge off.",
  ].join("\n"),
  sms: `${payload.title} is long overdue. We've charged ${formatCents(payload.amountCents)} to replace it.`,
});

export const render = (kind: NoticeKind, payload: NoticePayload, member: Member): Rendered => {
  switch (kind) {
    case "hold-ready":
      return holdReady(member, payload as HoldReadyPayload);
    case "overdue":
      return overdue(member, payload as OverduePayload);
    case "lost-billed":
      return lostBilled(member, payload as LostBilledPayload);
    default:
      throw new Error(`no template for notice kind "${kind}"`);
  }
};
