import type { JobContext } from "../context.ts";
import { sendPending } from "../dispatch.ts";

export const run = async ({ db, gateway, now, log }: JobContext): Promise<void> => {
  const counts = await sendPending(db, gateway, now);
  log(`send-notices: ${counts.sent} sent, ${counts.skipped} skipped, ${counts["no-address"]} without an address`);
};
