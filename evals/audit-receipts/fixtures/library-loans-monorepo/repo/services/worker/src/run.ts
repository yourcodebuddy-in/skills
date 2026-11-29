import type { Job, JobContext } from "./context.ts";
import { ATTEMPTS, NIGHTLY } from "./schedule.ts";
import type { JobName } from "./schedule.ts";

export type RunResult = { name: JobName; ok: boolean; attempts: number; error?: string };

const loadJob = async (name: JobName): Promise<Job> => (await import(`./jobs/${name}.ts`)) as Job;

/** Runs each job in turn. A job that throws is tried again; one job failing doesn't stop the others. */
export const runNightly = async (ctx: JobContext, names: readonly JobName[] = NIGHTLY): Promise<RunResult[]> => {
  const results: RunResult[] = [];
  for (const name of names) {
    const job = await loadJob(name);
    let attempts = 0;
    let lastError: unknown;
    while (attempts < ATTEMPTS) {
      attempts += 1;
      try {
        await job.run(ctx);
        lastError = undefined;
        break;
      } catch (error) {
        lastError = error;
        ctx.log(`${name} attempt ${attempts} failed: ${(error as Error).message}`);
      }
    }
    results.push(
      lastError === undefined
        ? { name, ok: true, attempts }
        : { name, ok: false, attempts, error: (lastError as Error).message },
    );
  }
  return results;
};
