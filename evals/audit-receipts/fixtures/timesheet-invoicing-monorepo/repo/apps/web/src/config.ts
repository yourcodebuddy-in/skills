export interface Config {
  port: number;
  databasePath: string;
  exportToken: string;
  sessionDays: number;
  secureCookies: boolean;
  notifyWebhookUrl: string | null;
}

const required = (env: NodeJS.ProcessEnv, name: string): string => {
  const value = env[name];
  if (!value) {
    throw new Error(`${name} must be set`);
  }
  return value;
};

export const loadConfig = (env: NodeJS.ProcessEnv = process.env): Config => ({
  port: Number(env.PORT ?? 3000),
  databasePath: env.DATABASE_PATH ?? "data/quarterhour.db",
  exportToken: required(env, "EXPORT_TOKEN"),
  sessionDays: Number(env.SESSION_DAYS ?? 14),
  secureCookies: env.SECURE_COOKIES !== "false",
  notifyWebhookUrl: env.NOTIFY_WEBHOOK_URL || null,
});
