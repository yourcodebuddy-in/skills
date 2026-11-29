export type WorkerConfig = {
  databasePath: string;
  timeZone: string;
  gatewayUrl: string;
  gatewayToken: string;
  catalogUrl: string;
  heartbeatUrl: string | null;
};

const required = (env: NodeJS.ProcessEnv, name: string): string => {
  const value = env[name];
  if (!value) {
    throw new Error(`${name} is not set; see docs/configuration.md`);
  }
  return value;
};

export const loadConfig = (env: NodeJS.ProcessEnv = process.env): WorkerConfig => ({
  databasePath: env.DATABASE_PATH ?? "shelfwise.db",
  timeZone: env.TIME_ZONE ?? "America/Chicago",
  gatewayUrl: required(env, "GATEWAY_URL"),
  gatewayToken: required(env, "GATEWAY_TOKEN"),
  catalogUrl: env.CATALOG_URL ?? "http://localhost:4300",
  heartbeatUrl: env.HEARTBEAT_URL || null,
});
