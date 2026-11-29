import type { JobContext } from "../context.ts";
import { sendPending } from "../dispatch.ts";

export const run = async ({ db, gateway, now, log }: JobContext): Promise<void> => {
  const counts = await sendPending(db, gateway, now, log);
  log(
    `send-notices: ${counts.sent} sent, ${counts.failed} failed, ${counts.skipped} skipped, ${counts["no-address"]} without an address`,
  );
};
