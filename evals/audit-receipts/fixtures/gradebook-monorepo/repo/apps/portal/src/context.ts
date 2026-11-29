import type { IncomingMessage, ServerResponse } from "node:http";
import type { PortalConfig } from "./config.ts";
import type { Db } from "./db.ts";
import type { Params } from "./router.ts";

export type Deps = {
  db: Db;
  config: PortalConfig;
  now: () => Date;
};

export type Context = Deps & {
  req: IncomingMessage;
  res: ServerResponse;
  url: URL;
  params: Params;
};

export type Handler = (ctx: Context) => Promise<void>;
