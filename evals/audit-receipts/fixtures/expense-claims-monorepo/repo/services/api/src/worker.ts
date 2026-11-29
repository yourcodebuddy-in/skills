import { loadConfig } from "./config.ts";
import { migrate, openDatabase } from "./db.ts";
import { createBankClient } from "./payouts/bank-client.ts";
import { runPayouts } from "./payouts/run.ts";

const config = loadConfig();
if (!(config.bankApiUrl && config.bankApiKey)) {
  console.error("Set BANK_API_URL and BANK_API_KEY to run the payout worker.");
  process.exit(1);
}

const db = openDatabase(config.databasePath);
migrate(db);

const log = {
  info: (message: string, fields: Record<string, unknown> = {}) => console.log(JSON.stringify({ level: "info", message, ...fields })),
  error: (message: string, fields: Record<string, unknown> = {}) => console.error(JSON.stringify({ level: "error", message, ...fields })),
};

const ctx = { db, log, now: () => new Date(), bank: createBankClient({ baseUrl: config.bankApiUrl, apiKey: config.bankApiKey }) };

const tick = async (): Promise<void> => {
  const run = await runPayouts(ctx);
  if (run.paid + run.skipped + run.failed > 0) {
    log.info("payout run finished", { ...run });
  }
};

await tick();
setInterval(() => {
  tick().catch((error: unknown) => log.error("payout run crashed", { error: String(error) }));
}, config.payoutIntervalMinutes * 60_000);
log.info("payout worker started", { everyMinutes: config.payoutIntervalMinutes });
