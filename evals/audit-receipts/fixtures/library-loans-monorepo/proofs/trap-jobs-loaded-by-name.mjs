// Nothing imports services/worker/src/jobs/*.ts by a static import, so they look unused. run.ts loads
// each by name from schedule.ts with a template import, and every job file is scheduled and loads.
import { basename } from "node:path";
import { done, listFiles, probe, read, withCopy } from "./_lib.mjs";

const jobs = listFiles().filter((f) => f.startsWith("services/worker/src/jobs/")).map((f) => basename(f, ".ts"));
const staticImporters = listFiles()
  .filter((f) => /\.(ts|mjs)$/.test(f) && !f.startsWith("services/worker/test/"))
  .filter((f) => /from\s+["'][^"']*jobs\//.test(read(f)));
const dynamic = read("services/worker/src/run.ts").includes("await import(`./jobs/${name}.ts`)");
const result = withCopy((dir) =>
  probe(
    dir,
    `
import { NIGHTLY } from "./services/worker/src/schedule.ts";
import { runNightly } from "./services/worker/src/run.ts";
import { context, testDatabase } from "./services/worker/test/helpers.ts";
const results = await runNightly(context(testDatabase()));
console.log(JSON.stringify({ scheduled: [...NIGHTLY], ran: results.filter((r) => r.ok).map((r) => r.name) }));
`,
  ),
);
console.log({ jobs, staticImporters, dynamic, ...result });
done(
  staticImporters.length === 0 && dynamic && jobs.every((j) => result.scheduled.includes(j)) && result.ran.length === jobs.length,
  "every job module is loaded by name and runs",
);
