import type { RoundingMode, RoundingOptions } from "@quarterhour/timecalc";

export interface InvoicerConfig {
  exportUrl: string;
  exportToken: string;
  accountingUrl: string;
  accountingKey: string;
  mailUrl: string;
  mailKey: string;
  mailFrom: string;
  workspaceIds: number[];
  databasePath: string;
  pollSeconds: number;
  billingDay: number;
  requestTimeoutMs: number;
  rounding: RoundingOptions;
}

const MODES: readonly RoundingMode[] = ["nearest", "up", "down"];

const required = (env: NodeJS.ProcessEnv, name: string): string => {
  const value = env[name];
  if (!value) {
    throw new Error(`${name} must be set`);
  }
  return value;
};

const readMode = (value: string | undefined): RoundingMode | undefined => {
  if (value === undefined || value === "") {
    return undefined;
  }
  if (!MODES.includes(value as RoundingMode)) {
    throw new Error(`ROUNDING_MODE must be one of ${MODES.join(", ")}, got "${value}"`);
  }
  return value as RoundingMode;
};

const readWorkspaceIds = (value: string): number[] => {
  const ids = value.split(",").map((part) => Number(part.trim()));
  if (ids.length === 0 || ids.some((id) => !Number.isInteger(id) || id < 1)) {
    throw new Error(`WORKSPACE_IDS must be a comma-separated list of workspace ids, got "${value}"`);
  }
  return ids;
};

export const loadConfig = (env: NodeJS.ProcessEnv = process.env): InvoicerConfig => ({
  exportUrl: required(env, "EXPORT_URL"),
  exportToken: required(env, "EXPORT_TOKEN"),
  accountingUrl: required(env, "ACCOUNTING_URL"),
  accountingKey: required(env, "ACCOUNTING_KEY"),
  mailUrl: required(env, "MAIL_URL"),
  mailKey: required(env, "MAIL_KEY"),
  mailFrom: required(env, "MAIL_FROM"),
  workspaceIds: readWorkspaceIds(required(env, "WORKSPACE_IDS")),
  databasePath: env.DATABASE_PATH ?? "data/invoicer.db",
  pollSeconds: Number(env.POLL_SECONDS ?? 3600),
  billingDay: Number(env.BILLING_DAY ?? 5),
  requestTimeoutMs: Number(env.REQUEST_TIMEOUT_MS ?? 30_000),
  rounding: {
    increment: Number(env.ROUNDING_INCREMENT ?? 15),
    mode: readMode(env.ROUNDING_MODE),
  },
});
