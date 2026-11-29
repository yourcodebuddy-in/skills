// The second commit adds services/invoicer/src/backoff.ts; nothing imports it or calls retryDelayMs.
import { existsSync } from "node:fs";
import { join } from "node:path";
import { finish, listFiles, read, root } from "../../proofs/_lib.mjs";

const exists = existsSync(join(root, "services/invoicer/src/backoff.ts"));
const users = listFiles().filter(
  (file) => file !== "services/invoicer/src/backoff.ts" && /\.(ts|mjs|js)$/.test(file) && /backoff(\.ts)?["']|retryDelayMs/.test(read(file)),
);
finish(exists && users.length === 0, [
  `backoff.ts exists: ${exists}`,
  `files that import backoff.ts or call retryDelayMs: ${users.length === 0 ? "none" : users.join(", ")}`,
  "worker.ts still computes the retry time itself (attempts * pollSeconds).",
]);
