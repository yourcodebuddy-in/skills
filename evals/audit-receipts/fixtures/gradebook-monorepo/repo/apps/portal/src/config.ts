export type PortalConfig = {
  port: number;
  databasePath: string;
  feedToken: string;
};

export const loadConfig = (env: NodeJS.ProcessEnv = process.env): PortalConfig => {
  const feedToken = env.FEED_TOKEN;
  if (!feedToken) {
    throw new Error("FEED_TOKEN is not set; the notifier uses it to read /internal routes");
  }
  return {
    port: Number(env.PORT ?? 3000),
    databasePath: env.DATABASE_PATH ?? "data/markbook.db",
    feedToken,
  };
};
