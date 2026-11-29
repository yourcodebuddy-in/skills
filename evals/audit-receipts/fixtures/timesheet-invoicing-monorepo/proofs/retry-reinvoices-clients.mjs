// When a job fails part-way, the retry runs the whole month again, so clients already invoiced
// and emailed get a second invoice and a second email.
import { copyTree, finish, lastJson, runScript } from "./_lib.mjs";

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
}));
`,
  );
  const out = lastJson(result.stdout, result.stderr);
  finish(out.globexInvoices === 2 && out.globexEmails === 2 && out.northwindInvoices === 2, [
    "First run: Globex invoiced and emailed, Northwind invoiced, Northwind's email fails (503), job goes back to pending.",
    "Second run after the retry delay:",
    JSON.stringify(out),
    "Globex, already billed, is invoiced and emailed again; Northwind's invoice is created twice in the accounting system.",
  ]);
} finally {
  cleanup();
}
