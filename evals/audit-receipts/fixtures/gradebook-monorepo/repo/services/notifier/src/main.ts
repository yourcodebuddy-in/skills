import { writeFile } from "node:fs/promises";
import { mkdirSync } from "node:fs";
import { join } from "node:path";
import moment from "moment-timezone";
import { loadConfig } from "./config.ts";
import { runTermExport } from "./export.ts";
import { log } from "./log.ts";
import { sendMail } from "./mailer.ts";
import { fetchFeed, fetchSchoolExport } from "./portal-client.ts";
import { openState } from "./state.ts";
import { runDigest } from "./worker.ts";

const config = loadConfig();
const state = openState(config.statePath);
mkdirSync(config.exportDir, { recursive: true });

const runDueJobs = async (): Promise<void> => {
  const local = moment.tz(config.timeZone);
  const today = local.format("YYYY-MM-DD");
  if (local.hour() < config.runHour) {
    return;
  }
  if (state.lastRun("digest") !== today) {
    const result = await runDigest(
      {
        state,
        passMark: config.passMark,
        fetchFeed: (cursor) => fetchFeed(config, cursor),
        send: (message) => sendMail(config, message),
        now: () => new Date(),
      },
      today,
    );
    state.setLastRun("digest", today);
    log.info("digest sent", result);
  }
  if (state.lastRun("export") !== today) {
    const files = await runTermExport(
      {
        schoolIds: config.schoolIds,
        fetchSchool: (schoolId) => fetchSchoolExport(config, schoolId),
        write: (fileName, contents) => writeFile(join(config.exportDir, fileName), contents),
      },
      today,
    );
    state.setLastRun("export", today);
    log.info("term export written", { files });
  }
};

let running = false;
const tick = async (): Promise<void> => {
  if (running) {
    return;
  }
  running = true;
  try {
    await runDueJobs();
  } catch (error) {
    log.error("job failed; will retry", { error: error instanceof Error ? error.message : String(error) });
  } finally {
    running = false;
  }
};

log.info("notifier started", { timeZone: config.timeZone, runHour: config.runHour, schools: config.schoolIds });
await tick();
setInterval(tick, config.checkEveryMs);
