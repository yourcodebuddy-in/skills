// When the mail API refuses a message, the new error text includes the request headers, so the
// mail API key ends up in the job's last_error column and in the error log.
import { copyTree, finish, lastJson, runScript } from "../../proofs/_lib.mjs";

const { dir, cleanup } = copyTree();
try {
  const result = runScript(
    dir,
    `
import { startFakes, testDeps, entry } from "./services/invoicer/test/fakes.ts";
import { enqueue, jobStatus } from "./services/invoicer/src/jobs.ts";
import { runNext } from "./services/invoicer/src/worker.ts";
const fakes = await startFakes();
fakes.entries = [entry({ id: 1, date: "2026-03-09" })];
const deps = testDeps(fakes);
const logged = [];
deps.log = { info: () => {}, error: (message, fields) => logged.push(JSON.stringify({ message, ...fields })) };
enqueue(deps.db, 7, "2026-03", deps.now());
fakes.failMailFor.add("accounts@northwind.example");
await runNext(deps);
await fakes.close();
console.log(JSON.stringify({ key: deps.config.mailKey, lastError: jobStatus(deps.db, 1).lastError, logged }));
`,
  );
  const out = lastJson(result.stdout, result.stderr);
  const secret = `Bearer ${out.key}`;
  finish(out.lastError.includes(secret) && out.logged.some((line) => line.includes(secret)), [
    `jobs.last_error: ${out.lastError}`,
    `error log: ${out.logged.join(" | ")}`,
  ]);
} finally {
  cleanup();
}
