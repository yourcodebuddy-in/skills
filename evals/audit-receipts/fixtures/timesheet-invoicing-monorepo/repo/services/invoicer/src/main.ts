import { mkdirSync } from "node:fs";
import { dirname } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";
import yargs from "yargs";
import { hideBin } from "yargs/helpers";
import { loadConfig } from "./config.ts";
import { openJobs, requeueRunning } from "./jobs.ts";
import { jsonLog } from "./log.ts";
import { type Deps, poll } from "./worker.ts";

const argv = yargs(hideBin(process.argv))
  .option("once", { type: "boolean", default: false, describe: "Poll once and exit, instead of running forever" })
  .strict()
  .parseSync();

const config = loadConfig();
mkdirSync(dirname(config.databasePath), { recursive: true });
const db = openJobs(config.databasePath);
const deps: Deps = { config, db, log: jsonLog, now: () => new Date() };

const requeued = requeueRunning(db, deps.now());
if (requeued > 0) {
  jsonLog.info("requeued jobs left running", { count: requeued });
}

if (argv.once) {
  await poll(deps);
  db.close();
} else {
  for (;;) {
    await poll(deps);
    await sleep(config.pollSeconds * 1000);
  }
}
