import type { Config } from "./config.ts";
import type { Db } from "./db.ts";
import type { BankClient } from "./payouts/bank-client.ts";
import type { User } from "./store/users.ts";

export interface AppRequest {
  method: string;
  url: string;
  headers: Record<string, string | undefined>;
  body: Buffer;
}

export interface AppResponse {
  status: number;
  headers: Record<string, string>;
  body: string | Buffer;
}

export interface Logger {
  info(message: string, fields?: Record<string, unknown>): void;
  error(message: string, fields?: Record<string, unknown>): void;
}

export interface Context {
  config: Config;
  db: Db;
  log: Logger;
  now: () => Date;
  bank: BankClient;
}

export interface RouteRequest extends AppRequest {
  params: Record<string, string>;
  query: URLSearchParams;
  user: User;
}

export type Handler = (ctx: Context, req: RouteRequest) => AppResponse | Promise<AppResponse>;

export interface Route {
  method: string;
  path: string;
  handler: Handler;
}

export class HttpError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

export const json = (status: number, data: unknown): AppResponse => ({
  status,
  headers: { "content-type": "application/json; charset=utf-8" },
  body: JSON.stringify(data),
});

export const readJson = (req: AppRequest): unknown => {
  try {
    return JSON.parse(req.body.toString("utf8") || "null");
  } catch {
    throw new HttpError(400, "bad_json", "The request body is not valid JSON");
  }
};

export const idParam = (req: RouteRequest, name: string): number => {
  const value = Number(req.params[name]);
  if (!Number.isSafeInteger(value) || value <= 0) {
    throw new HttpError(404, "not_found", "Not found");
  }
  return value;
};

export const requireRole = (user: User, ...roles: User["role"][]): void => {
  if (!roles.includes(user.role)) {
    throw new HttpError(403, "forbidden", `Only ${roles.join(" or ")} users can do this`);
  }
};
