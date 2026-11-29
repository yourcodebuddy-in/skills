import type { DatabaseSync } from "node:sqlite";

import type { Member, NoticeKind } from "@shelfwise/circulation";

import type { Gateway, OutgoingMessage } from "./gateway.ts";
import { loadMember } from "./members.ts";
import { render } from "./messages.ts";

type OutboxRow = { id: number; member_id: number; kind: NoticeKind; payload: string };

export type Outcome = "sent" | "skipped" | "no-address" | "failed";

const BATCH = 500;

const toMessage = (member: Member, kind: NoticeKind, payload: string): OutgoingMessage | Outcome => {
  const rendered = render(kind, JSON.parse(payload), member);
  switch (member.notifyBy) {
    case "email":
      return member.email ? { channel: "email", to: member.email, subject: rendered.subject, body: rendered.body } : "no-address";
    case "sms":
    case "text":
      return member.phone ? { channel: "sms", to: member.phone, body: rendered.sms } : "no-address";
    default:
      return "skipped";
  }
};

/**
 * Sends every notice waiting in the outbox and records what happened to each. Each row is claimed
 * before it is sent, so two runs that overlap can't both send it, and a notice the gateway refuses is
 * recorded as failed without holding up the rest.
 */
export const sendPending = async (
  db: DatabaseSync,
  gateway: Gateway,
  now: Date,
  log: (line: string) => void = () => {},
): Promise<Record<Outcome, number>> => {
  const counts: Record<Outcome, number> = { sent: 0, skipped: 0, "no-address": 0, failed: 0 };
  const rows = db
    .prepare("SELECT id, member_id, kind, payload FROM outbox WHERE sent_at IS NULL ORDER BY id LIMIT ?")
    .all(BATCH) as OutboxRow[];
  const claim = db.prepare("UPDATE outbox SET sent_at = ? WHERE id = ? AND sent_at IS NULL");
  const record = db.prepare("UPDATE outbox SET outcome = ? WHERE id = ?");

  for (const row of rows) {
    if (claim.run(now.toISOString(), row.id).changes === 0) {
      continue;
    }
    const member = loadMember(db, row.member_id);
    const message = member ? toMessage(member, row.kind, row.payload) : "no-address";
    let outcome: Outcome;
    if (typeof message === "string") {
      outcome = message;
    } else {
      try {
        await gateway.send(message);
        outcome = "sent";
      } catch (error) {
        log(`notice ${row.id}: ${(error as Error).message}`);
        outcome = "failed";
      }
    }
    record.run(outcome, row.id);
    counts[outcome] += 1;
  }
  return counts;
};
