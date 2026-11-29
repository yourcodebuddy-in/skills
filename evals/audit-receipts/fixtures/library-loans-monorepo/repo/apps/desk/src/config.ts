export type DeskConfig = {
  port: number;
  databasePath: string;
  timeZone: string;
  catalogUrl: string;
  sessionHours: number;
};

export const loadConfig = (env: NodeJS.ProcessEnv = process.env): DeskConfig => ({
  port: Number(env.PORT ?? 4100),
  databasePath: env.DATABASE_PATH ?? "shelfwise.db",
  timeZone: env.TIME_ZONE ?? "America/Chicago",
  catalogUrl: env.CATALOG_URL ?? "http://localhost:4300",
  sessionHours: Number(env.SESSION_HOURS ?? 10),
});
