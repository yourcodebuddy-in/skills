import { isPastPickup, nextInQueue, readyHold } from "@shelfwise/circulation";
import type { Hold, HoldReadyPayload } from "@shelfwise/circulation";

import type { JobContext } from "../context.ts";
import { inTransaction } from "../db.ts";

type HoldRow = {
  id: number;
  title_id: number;
  member_id: number;
  library_id: number;
  pickup_branch_id: number;
  placed_at: string;
  status: Hold["status"];
  ready_on: string | null;
  pickup_by: string | null;
  item_id: number | null;
};

const toHold = (row: HoldRow): Hold => ({
  id: row.id,
  titleId: row.title_id,
  memberId: row.member_id,
  libraryId: row.library_id,
  pickupBranchId: row.pickup_branch_id,
  placedAt: row.placed_at,
  status: row.status,
  readyOn: row.ready_on,
  pickupBy: row.pickup_by,
});

/** Ready holds not collected in time expire, and their item goes to the next patron in line. */
export const run = ({ db, now, today, log }: JobContext): void => {
  const ready = db.prepare("SELECT * FROM holds WHERE status = 'ready'").all() as HoldRow[];
  const waiting = db.prepare("SELECT * FROM holds WHERE title_id = ? AND status = 'waiting'");
  let expired = 0;

  for (const row of ready) {
    if (!isPastPickup(toHold(row), today)) {
      continue;
    }
    inTransaction(db, () => {
      db.prepare("UPDATE holds SET status = 'expired' WHERE id = ?").run(row.id);
      const next = nextInQueue((waiting.all(row.title_id) as HoldRow[]).map(toHold), row.title_id);
      if (!next) {
        db.prepare("UPDATE items SET status = 'available' WHERE id = ?").run(row.item_id);
        return;
      }
      const filled = readyHold(next, today);
      db.prepare("UPDATE holds SET status = 'ready', item_id = ?, ready_on = ?, pickup_by = ? WHERE id = ?").run(
        row.item_id,
        filled.readyOn,
        filled.pickupBy,
        next.id,
      );
      const title = db.prepare("SELECT name FROM titles WHERE id = ?").get(row.title_id) as { name: string };
      const branch = db.prepare("SELECT name FROM branches WHERE id = ?").get(next.pickupBranchId) as { name: string };
      const payload: HoldReadyPayload = {
        holdId: next.id,
        title: title.name,
        branch: branch.name,
        pickupBy: filled.pickupBy ?? today,
      };
      db.prepare(
        "INSERT INTO outbox (library_id, member_id, kind, payload, created_at) VALUES (?, ?, 'hold-ready', ?, ?)",
      ).run(next.libraryId, next.memberId, JSON.stringify(payload), now.toISOString());
    });
    expired += 1;
  }
  log(`expire-holds: ${expired} expired`);
};
