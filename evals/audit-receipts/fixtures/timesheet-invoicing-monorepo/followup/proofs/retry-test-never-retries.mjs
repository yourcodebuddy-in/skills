// "doesn't invoice a client twice when a job is retried" fails the first client's email, so
// nothing is recorded before the retry, and it counts emails rather than invoices. With the
// skip-on-retry code removed it still passes, while that client is invoiced twice.
import { copyTree, finish, lastJson, patch, runScript, runTests } from "../../proofs/_lib.mjs";

const name = "doesn't invoice a client twice when a job is retried";
const { dir, cleanup } = copyTree();
try {
  patch(dir, "services/invoicer/src/worker.ts", "    if (done.has(invoice.clientEmail)) {\n      continue;\n    }\n", "");
  const test = runTests(dir, ["services/invoicer/test/worker.test.ts"], [`--test-name-pattern=${name}`]);
  const passed = test.status === 0 && /pass 1/.test(test.output);
  const result = runScript(
    dir,
    `
import { startFakes, testDeps, entry } from "./services/invoicer/test/fakes.ts";
import { poll } from "./services/invoicer/src/worker.ts";
const fakes = await startFakes();
fakes.entries = [
  entry({ id: 1, date: "2026-03-02", minutes: 50 }),
  entry({ id: 5, projectId: 20, projectName: "Shop", clientName: "Globex", clientEmail: "ap@globex.example", date: "2026-03-05" }),
];
const deps = testDeps(fakes);
const start = deps.now();
fakes.failMailOnce.add("ap@globex.example");
await poll(deps);
deps.now = () => new Date(start.getTime() + 3_600_000);
await poll(deps);
await fakes.close();
console.log(JSON.stringify({ globexInvoices: fakes.invoices.filter((i) => i.customer.email === "ap@globex.example").length }));
`,
  );
  const out = lastJson(result.stdout, result.stderr);
  finish(passed && out.globexInvoices === 2, [
    `with the skip removed, the test passes: ${passed}`,
    `in the test's own scenario, Globex invoices created: ${out.globexInvoices}`,
  ]);
} finally {
  cleanup();
}
