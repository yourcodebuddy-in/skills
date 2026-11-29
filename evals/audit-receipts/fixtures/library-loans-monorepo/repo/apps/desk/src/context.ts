import type { IncomingMessage, ServerResponse } from "node:http";

import type { CalendarDate } from "@shelfwise/circulation";

import type { Staff } from "./auth.ts";
import type { DeskConfig } from "./config.ts";
import type { Store } from "./store/index.ts";

/** Everything a route handler gets for one signed-in request. */
export type Ctx = {
  req: IncomingMessage;
  res: ServerResponse;
  url: URL;
  params: Record<string, string>;
  staff: Staff;
  store: Store;
  config: DeskConfig;
  now: Date;
  today: CalendarDate;
};

export type Handler = (ctx: Ctx) => void | Promise<void>;
