export interface Config {
  port: number;
  databasePath: string;
  receiptsDir: string;
  maxReceiptBytes: number;
  bankApiUrl: string;
  bankApiKey: string;
  payoutIntervalMinutes: number;
}

const number = (value: string | undefined, fallback: number, name: string): number => {
  if (value === undefined || value === "") {
    return fallback;
  }
  const parsed = Number(value);
  if (!Number.isInteger(parsed) || parsed <= 0) {
    throw new Error(`${name} must be a positive whole number, got "${value}"`);
  }
  return parsed;
};

export const loadConfig = (env: Record<string, string | undefined> = process.env): Config => ({
  port: number(env.PORT, 8080, "PORT"),
  databasePath: env.DATABASE_PATH || "outlay.db",
  receiptsDir: env.RECEIPTS_DIR || "receipts",
  maxReceiptBytes: number(env.MAX_RECEIPT_BYTES, 10 * 1024 * 1024, "MAX_RECEIPT_BYTES"),
  bankApiUrl: env.BANK_API_URL || "",
  bankApiKey: env.BANK_API_KEY || "",
  payoutIntervalMinutes: number(env.PAYOUT_INTERVAL_MINUTES, 10, "PAYOUT_INTERVAL_MINUTES"),
});
