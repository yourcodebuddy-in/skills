import { localDate } from "@shelfwise/circulation";

import { loadConfig } from "./config.ts";
import { openDatabase } from "./db.ts";
import { createGateway } from "./gateway.ts";
import { ping } from "./heartbeat.ts";
import { runNightly } from "./run.ts";

const config = loadConfig();
const db = openDatabase(config.databasePath);
const now = new Date();

const results = await runNightly({
  db,
  now,
  today: localDate(now, config.timeZone),
  gateway: createGateway(config.gatewayUrl, config.gatewayToken),
  catalogUrl: config.catalogUrl,
  log: (line) => console.log(line),
});

for (const result of results) {
  console.log(`${result.ok ? "ok  " : "FAIL"} ${result.name} (${result.attempts} attempt${result.attempts === 1 ? "" : "s"})`);
}
db.close();

if (results.every((result) => result.ok)) {
  await ping(config.heartbeatUrl);
} else {
  process.exitCode = 1;
}
