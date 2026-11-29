import type { DatabaseSync } from "node:sqlite";
import { createInvoice } from "./accounting.ts";
import type { InvoicerConfig } from "./config.ts";
import { fetchApproved } from "./export-client.ts";
import { buildInvoices } from "./invoices.ts";
import { claimNext, enqueue, invoicedClients, type Job, markDone, markFailed, recordInvoiced } from "./jobs.ts";
import type { Log } from "./log.ts";
import { sendInvoiceEmail } from "./mailer.ts";
import { monthRange, previousPeriod } from "./period.ts";

export interface Deps {
  config: InvoicerConfig;
  db: DatabaseSync;
  log: Log;
  now: () => Date;
}

/** Bills one workspace for one month: an invoice per client, created and then emailed. */
export const runJob = async (deps: Deps, job: Job): Promise<number> => {
  const entries = await fetchApproved(deps.config, job.workspaceId, monthRange(job.period));
  const invoices = buildInvoices(job.workspaceId, job.period, entries, deps.config.rounding);
  const done = invoicedClients(deps.db, job.id);
  for (const invoice of invoices) {
    if (done.has(invoice.clientEmail)) {
      continue;
    }
    const created = await createInvoice(deps.config, invoice);
    await sendInvoiceEmail(deps.config, invoice, created);
    recordInvoiced(deps.db, job.id, invoice.clientEmail, created.number, deps.now());
    deps.log.info("invoice sent", {
      workspaceId: job.workspaceId,
      period: job.period,
      client: invoice.clientEmail,
      number: created.number,
      totalCents: invoice.totalCents,
    });
  }
  return invoices.length;
};

/** Runs the next due job, if any. Returns false when there was nothing to do. */
export const runNext = async (deps: Deps): Promise<boolean> => {
  const job = claimNext(deps.db, deps.now());
  if (!job) {
    return false;
  }
  try {
    const count = await runJob(deps, job);
    markDone(deps.db, job.id, count, deps.now());
  } catch (error) {
    const retryAt = new Date(deps.now().getTime() + job.attempts * deps.config.pollSeconds * 1000);
    markFailed(deps.db, job.id, String(error), retryAt, deps.now());
    deps.log.error("billing job failed", { jobId: job.id, attempts: job.attempts, error: String(error) });
  }
  return true;
};

/** From the billing day on, queues last month for every workspace. Safe to call on every poll. */
export const scheduleLastMonth = (deps: Deps): void => {
  if (deps.now().getUTCDate() < deps.config.billingDay) {
    return;
  }
  const period = previousPeriod(deps.now());
  for (const workspaceId of deps.config.workspaceIds) {
    if (enqueue(deps.db, workspaceId, period, deps.now())) {
      deps.log.info("billing job queued", { workspaceId, period });
    }
  }
};

export const poll = async (deps: Deps): Promise<void> => {
  scheduleLastMonth(deps);
  while (await runNext(deps)) {
    // Keep going until no job is due.
  }
};
