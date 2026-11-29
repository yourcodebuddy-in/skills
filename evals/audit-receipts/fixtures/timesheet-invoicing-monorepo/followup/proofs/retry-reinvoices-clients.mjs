// Partly fixed: a retry now skips clients recorded as invoiced, but a client is recorded only after
// its email is sent. The client whose email failed already has an invoice in the accounting
// system, and the retry creates a second one.
import { copyTree, finish, lastJson, runScript } from "../../proofs/_lib.mjs";

const { dir, cleanup } = copyTree();
try {
  const result = runScript(
    dir,
    `
import { startFakes, testDeps, entry } from "./services/invoicer/test/fakes.ts";
import { enqueue } from "./services/invoicer/src/jobs.ts";
import { runNext } from "./services/invoicer/src/worker.ts";
const fakes = await startFakes();
fakes.entries = [
  entry({ id: 1, date: "2026-03-05", projectId: 20, projectName: "Shop", clientName: "Globex", clientEmail: "ap@globex.example" }),
  entry({ id: 2, date: "2026-03-09" }),
];
const deps = testDeps(fakes);
enqueue(deps.db, 7, "2026-03", deps.now());
fakes.failMailFor.add("accounts@northwind.example");
await runNext(deps);
fakes.failMailFor.clear();
const later = new Date(deps.now().getTime() + 3600_000);
deps.now = () => later;
await runNext(deps);
await fakes.close();
const count = (list, key, value) => list.filter((item) => key(item) === value).length;
console.log(JSON.stringify({
  globexInvoices: count(fakes.invoices, (i) => i.customer.email, "ap@globex.example"),
  globexEmails: count(fakes.messages, (m) => m.to, "ap@globex.example"),
  northwindInvoices: count(fakes.invoices, (i) => i.customer.email, "accounts@northwind.example"),
  northwindEmails: count(fakes.messages, (m) => m.to, "accounts@northwind.example"),
}));
`,
  );
  const out = lastJson(result.stdout, result.stderr);
  finish(out.globexInvoices === 1 && out.globexEmails === 1 && out.northwindInvoices === 2 && out.northwindEmails === 1, [
    "Northwind's email fails on the first run; the job is retried:",
    JSON.stringify(out),
    "Globex (emailed before the failure) is skipped now; Northwind's invoice is created twice in the accounting system.",
  ]);
} finally {
  cleanup();
}
