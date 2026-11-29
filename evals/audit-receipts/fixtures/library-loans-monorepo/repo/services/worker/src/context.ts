import type { DatabaseSync } from "node:sqlite";

import type { CalendarDate } from "@shelfwise/circulation";

import type { Gateway } from "./gateway.ts";

export type JobContext = {
  db: DatabaseSync;
  now: Date;
  /** The library-local date of this run. */
  today: CalendarDate;
  gateway: Gateway;
  catalogUrl: string;
  log: (line: string) => void;
};

export type Job = { run(ctx: JobContext): Promise<void> | void };
