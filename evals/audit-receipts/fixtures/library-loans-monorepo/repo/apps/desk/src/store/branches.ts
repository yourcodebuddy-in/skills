import type { DatabaseSync } from "node:sqlite";

import type { BranchCalendar } from "@shelfwise/circulation";

type BranchRow = { id: number; name: string; closed_weekdays: string; closures: string };

export type Branch = { id: number; name: string; calendar: BranchCalendar };

const toBranch = (row: BranchRow): Branch => ({
  id: row.id,
  name: row.name,
  calendar: { closedWeekdays: JSON.parse(row.closed_weekdays), closures: JSON.parse(row.closures) },
});

export const branchStore = (db: DatabaseSync) => ({
  get: (libraryId: number, id: number): Branch | undefined => {
    const row = db.prepare("SELECT * FROM branches WHERE library_id = ? AND id = ?").get(libraryId, id);
    return row ? toBranch(row as BranchRow) : undefined;
  },
  list: (libraryId: number): Branch[] =>
    (db.prepare("SELECT * FROM branches WHERE library_id = ? ORDER BY name").all(libraryId) as BranchRow[]).map(toBranch),
});
