import { mkdirSync } from "node:fs";
import { createServer } from "node:http";
import { dirname } from "node:path";
import { createApp } from "./app.ts";
import { loadConfig } from "./config.ts";
import { openDatabase } from "./db.ts";
import { jsonLogger } from "./log.ts";

const REQUEST_TIMEOUT_MS = 30_000;

const config = loadConfig();
mkdirSync(dirname(config.databasePath), { recursive: true });
const db = openDatabase(config.databasePath);
const app = createApp(config, db, jsonLogger);

const server = createServer((req, res) => {
  void app(req, res);
});
server.requestTimeout = REQUEST_TIMEOUT_MS;

server.listen(config.port, () => {
  jsonLogger.info("listening", { port: config.port });
});

const shutDown = (): void => {
  server.close(() => {
    db.close();
    process.exit(0);
  });
};

process.on("SIGTERM", shutDown);
process.on("SIGINT", shutDown);
