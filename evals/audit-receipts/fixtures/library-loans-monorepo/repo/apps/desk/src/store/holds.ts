import type { DatabaseSync } from "node:sqlite";

import type { Hold } from "@shelfwise/circulation";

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
};

export type HoldWithTitle = Hold & { title: string };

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

const withTitle = (row: HoldRow & { title: string }): HoldWithTitle => ({ ...toHold(row), title: row.title });

export const holdStore = (db: DatabaseSync) => ({
  listActive: (libraryId: number): HoldWithTitle[] =>
    (
      db
        .prepare(
          `SELECT holds.*, titles.name AS title FROM holds JOIN titles ON titles.id = holds.title_id
           WHERE holds.library_id = ? AND holds.status IN ('waiting', 'ready')
           ORDER BY holds.placed_at, holds.id`,
        )
        .all(libraryId) as (HoldRow & { title: string })[]
    ).map(withTitle),

  listForMember: (memberId: number): HoldWithTitle[] =>
    (
      db
        .prepare(
          `SELECT holds.*, titles.name AS title FROM holds JOIN titles ON titles.id = holds.title_id
           WHERE holds.member_id = ? AND holds.status IN ('waiting', 'ready')
           ORDER BY holds.placed_at`,
        )
        .all(memberId) as (HoldRow & { title: string })[]
    ).map(withTitle),

  waitingForTitle: (titleId: number): Hold[] =>
    (db.prepare("SELECT * FROM holds WHERE title_id = ? AND status = 'waiting'").all(titleId) as HoldRow[]).map(toHold),

  readyForItem: (itemId: number): Hold | undefined => {
    const row = db.prepare("SELECT * FROM holds WHERE item_id = ? AND status = 'ready'").get(itemId);
    return row ? toHold(row as HoldRow) : undefined;
  },

  place: (hold: { libraryId: number; titleId: number; memberId: number; pickupBranchId: number; placedAt: string }) => {
    db.prepare(
      "INSERT INTO holds (library_id, title_id, member_id, pickup_branch_id, placed_at) VALUES (?, ?, ?, ?, ?)",
    ).run(hold.libraryId, hold.titleId, hold.memberId, hold.pickupBranchId, hold.placedAt);
  },

  markReady: (hold: Hold, itemId: number): void => {
    db.prepare("UPDATE holds SET status = 'ready', item_id = ?, ready_on = ?, pickup_by = ? WHERE id = ?").run(
      itemId,
      hold.readyOn,
      hold.pickupBy,
      hold.id,
    );
  },

  markCollected: (id: number): void => {
    db.prepare("UPDATE holds SET status = 'collected' WHERE id = ?").run(id);
  },
});
