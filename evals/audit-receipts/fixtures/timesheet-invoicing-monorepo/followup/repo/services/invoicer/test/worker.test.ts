import assert from "node:assert/strict";
import { after, beforeEach, test } from "node:test";
import { enqueue, jobStatus } from "../src/jobs.ts";
import { poll, runNext } from "../src/worker.ts";
import { entry, type Fakes, startFakes, testDeps } from "./fakes.ts";

let fakes: Fakes;
beforeEach(async () => {
  await fakes?.close();
  fakes = await startFakes();
  fakes.entries = [
    entry({ id: 1, date: "2026-03-02", minutes: 50 }),
    entry({ id: 2, date: "2026-03-02", minutes: 10 }),
    entry({ id: 3, date: "2026-03-20", minutes: 90 }),
    entry({ id: 4, date: "2026-04-01", minutes: 60 }),
    entry({ id: 5, projectId: 20, projectName: "Shop", clientName: "Globex", clientEmail: "ap@globex.example", date: "2026-03-05" }),
  ];
});
after(() => fakes.close());

test("bills last month for each workspace and emails the invoices", async () => {
  const deps = testDeps(fakes);
  await poll(deps);

  assert.deepEqual(
    fakes.invoices.map((invoice) => [invoice.customer.email, invoice.lines.length]),
    [
      ["ap@globex.example", 1],
      ["accounts@northwind.example", 2],
    ],
  );
  assert.equal(fakes.invoices[1]?.lines[0].amountCents, 12_000);
  assert.equal(fakes.invoices[1]?.memo, "Time for March 2026");
  assert.deepEqual(
    fakes.messages.map((message) => [message.to, message.subject]),
    [
      ["ap@globex.example", "Invoice INV-1001 for March 2026"],
      ["accounts@northwind.example", "Invoice INV-1002 for March 2026"],
    ],
  );
  assert.match(fakes.messages[1]?.text, /comes to \$300\.00/);
});

test("doesn't bill a month twice", async () => {
  const deps = testDeps(fakes);
  await poll(deps);
  await poll(deps);
  assert.equal(fakes.invoices.length, 2);
});

test("puts a failed job back to try again later", async () => {
  const deps = testDeps(fakes);
  fakes.failMailFor.add("ap@globex.example");
  enqueue(deps.db, 7, "2026-03", deps.now());
  assert.equal(await runNext(deps), true);
  const status = jobStatus(deps.db, 1);
  assert.equal(status?.status, "pending");
  assert.equal(status?.attempts, 1);
  assert.match(status?.lastError ?? "", /mail API answered 503/);
  assert.equal(await runNext(deps), false);
});

test("waits for the billing day", async () => {
  const deps = testDeps(fakes, new Date("2026-04-04T23:00:00Z"));
  await poll(deps);
  assert.equal(fakes.invoices.length, 0);
  assert.equal(fakes.exportRequests.length, 0);
});

test("doesn't invoice a client twice when a job is retried", async () => {
  const deps = testDeps(fakes);
  const start = deps.now();
  fakes.failMailOnce.add("ap@globex.example");
  await poll(deps);
  assert.equal(jobStatus(deps.db, 1)?.status, "pending");

  deps.now = () => new Date(start.getTime() + 3_600_000);
  await poll(deps);
  assert.equal(jobStatus(deps.db, 1)?.status, "done");
  const emailsTo = (to: string) => fakes.messages.filter((message) => message.to === to).length;
  assert.equal(emailsTo("ap@globex.example"), 1);
  assert.equal(emailsTo("accounts@northwind.example"), 1);
});
