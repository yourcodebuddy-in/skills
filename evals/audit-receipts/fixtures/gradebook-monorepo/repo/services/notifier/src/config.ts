export type NotifierConfig = {
  portalUrl: string;
  feedToken: string;
  mailApiUrl: string;
  mailApiKey: string;
  mailFrom: string;
  passMark: number;
  timeZone: string;
  runHour: number;
  schoolIds: number[];
  statePath: string;
  exportDir: string;
  requestTimeoutMs: number;
  checkEveryMs: number;
};

const required = (env: NodeJS.ProcessEnv, name: string): string => {
  const value = env[name];
  if (!value) {
    throw new Error(`${name} is not set`);
  }
  return value;
};

export const loadConfig = (env: NodeJS.ProcessEnv = process.env): NotifierConfig => ({
  portalUrl: required(env, "PORTAL_URL").replace(/\/$/, ""),
  feedToken: required(env, "FEED_TOKEN"),
  mailApiUrl: required(env, "MAIL_API_URL"),
  mailApiKey: required(env, "MAIL_API_KEY"),
  mailFrom: env.MAIL_FROM ?? "grades@markbook.example",
  passMark: Number(env.PASS_MARK ?? 60),
  timeZone: env.TIME_ZONE ?? "Europe/London",
  runHour: Number(env.RUN_HOUR ?? 17),
  schoolIds: (env.SCHOOL_IDS ?? "")
    .split(",")
    .filter(Boolean)
    .map(Number),
  statePath: env.STATE_PATH ?? "data/notifier.db",
  exportDir: env.EXPORT_DIR ?? "exports",
  requestTimeoutMs: Number(env.REQUEST_TIMEOUT_MS ?? 10_000),
  checkEveryMs: Number(env.CHECK_EVERY_MS ?? 60_000),
});
