import type { DatabaseSync } from "node:sqlite";

import { branchStore } from "./branches.ts";
import { fineStore } from "./fines.ts";
import { holdStore } from "./holds.ts";
import { itemStore } from "./items.ts";
import { loanStore } from "./loans.ts";
import { memberStore } from "./members.ts";
import { outboxStore } from "./outbox.ts";
import { staffStore } from "./staff.ts";

export const createStore = (db: DatabaseSync) => ({
  branches: branchStore(db),
  fines: fineStore(db),
  holds: holdStore(db),
  items: itemStore(db),
  loans: loanStore(db),
  members: memberStore(db),
  outbox: outboxStore(db),
  staff: staffStore(db),
  /** Runs `work` in one transaction: all of its writes happen, or none do. */
  transaction: <T>(work: () => T): T => {
    db.exec("BEGIN IMMEDIATE");
    try {
      const result = work();
      db.exec("COMMIT");
      return result;
    } catch (error) {
      db.exec("ROLLBACK");
      throw error;
    }
  },
});

export type Store = ReturnType<typeof createStore>;
