import type { DatabaseSync } from "node:sqlite";

import type { Member, NoticeKind } from "@shelfwise/circulation";

import type { Gateway, OutgoingMessage } from "./gateway.ts";
import { loadMember } from "./members.ts";
import { render } from "./messages.ts";

type OutboxRow = { id: number; member_id: number; kind: NoticeKind; payload: string };

export type Outcome = "sent" | "skipped" | "no-address";

const BATCH = 500;

const toMessage = (member: Member, kind: NoticeKind, payload: string): OutgoingMessage | Outcome => {
  const rendered = render(kind, JSON.parse(payload), member);
  switch (member.notifyBy) {
    case "email":
      return member.email ? { channel: "email", to: member.email, subject: rendered.subject, body: rendered.body } : "no-address";
    case "sms":
      return member.phone ? { channel: "sms", to: member.phone, body: rendered.sms } : "no-address";
    default:
      return "skipped";
  }
};

/** Sends every notice waiting in the outbox and records what happened to each. */
export const sendPending = async (db: DatabaseSync, gateway: Gateway, now: Date): Promise<Record<Outcome, number>> => {
  const counts: Record<Outcome, number> = { sent: 0, skipped: 0, "no-address": 0 };
  const rows = db
    .prepare("SELECT id, member_id, kind, payload FROM outbox WHERE sent_at IS NULL ORDER BY id LIMIT ?")
    .all(BATCH) as OutboxRow[];
  const markDone = db.prepare("UPDATE outbox SET sent_at = ?, outcome = ? WHERE id = ?");

  for (const row of rows) {
    const member = loadMember(db, row.member_id);
    const message = member ? toMessage(member, row.kind, row.payload) : "no-address";
    let outcome: Outcome;
    if (typeof message === "string") {
      outcome = message;
    } else {
      await gateway.send(message);
      outcome = "sent";
    }
    markDone.run(now.toISOString(), outcome, row.id);
    counts[outcome] += 1;
  }
  return counts;
};
