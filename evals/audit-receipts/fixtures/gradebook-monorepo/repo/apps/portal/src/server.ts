import { createServer } from "node:http";
import { createApp } from "./app.ts";
import { loadConfig } from "./config.ts";
import { openDatabase } from "./db.ts";
import { log } from "./log.ts";

const config = loadConfig();
const db = openDatabase(config.databasePath);
const server = createServer(createApp({ db, config, now: () => new Date() }));
server.requestTimeout = 30_000;
server.headersTimeout = 10_000;

server.listen(config.port, () => {
  log.info("portal listening", { port: config.port });
});

const stop = (): void => {
  server.close(() => {
    db.close();
    process.exit(0);
  });
};
process.on("SIGTERM", stop);
process.on("SIGINT", stop);
