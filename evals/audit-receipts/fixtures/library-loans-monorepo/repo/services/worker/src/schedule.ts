// The nightly jobs, in the order they run. Each name is a module in ./jobs/ that exports run(ctx).
export const NIGHTLY = ["expire-holds", "overdue-notices", "bill-lost-items", "send-notices"] as const;

export type JobName = (typeof NIGHTLY)[number];

/** Attempts per job before the run reports it as failed. */
export const ATTEMPTS = 2;
