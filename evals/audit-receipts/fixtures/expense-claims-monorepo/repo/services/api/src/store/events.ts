import type { Db } from "../db.ts";

export interface ClaimEvent {
  actor: string;
  kind: string;
  detail: string;
  at: string;
}

export const recordEvent = (
  db: Db,
  event: { claimId: number; actor: string; kind: string; detail?: string },
  now: Date,
): void => {
  db.prepare("INSERT INTO claim_events (claim_id, actor, kind, detail, at) VALUES (?, ?, ?, ?, ?)").run(
    event.claimId,
    event.actor,
    event.kind,
    event.detail ?? "",
    now.toISOString(),
  );
};

export const listEvents = (db: Db, claimId: number): ClaimEvent[] =>
  db
    .prepare("SELECT actor, kind, detail, at FROM claim_events WHERE claim_id = ? ORDER BY id")
    .all(claimId) as unknown as ClaimEvent[];
