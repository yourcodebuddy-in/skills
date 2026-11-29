// The worker starts runPayouts with setInterval and never waits for the previous run. runPayouts reads the
// approved claims, calls the bank, and only then marks each claim paid, so a run that outlasts the interval
// (a backlog, a slow bank) overlaps the next one and both pay the same claims.
import { check, load, read, testApp } from "./lib.mjs";

const { runPayouts } = await load("services/api/src/payouts/run.ts");
const { fakeBank } = await load("services/api/test/helpers.ts");

const bank = fakeBank({ delayMs: 50 });
const { t, line, submittedClaim } = await testApp({ bank });
const company = t.addCompany();
const employee = t.addPerson(company, "employee", "Ana");
const manager = t.addPerson(company, "manager");
for (const amount of [1800, 2400]) {
  const id = await submittedClaim(t, employee, [line({ amountMinor: amount })]);
  await t.call("POST", `/claims/${id}/approve`, { token: manager.token });
}

const [first, second] = await Promise.all([runPayouts(t.ctx), runPayouts(t.ctx)]);
const payouts = t.db.prepare("SELECT claim_id, amount_minor FROM payouts ORDER BY id").all();
console.log("runs:", first, second);
console.log("bank transfers:", bank.transfers.map((tr) => `${tr.reference} ${tr.amountMinor}`), "| payout rows:", payouts.length);

const worker = read("services/api/src/worker.ts");
check(/setInterval\(\(\) => \{\s*tick\(\)/.test(worker) && !/running|inFlight|busy/.test(worker), "the worker starts a run on every interval whether or not the last one finished");
check(bank.transfers.length === 4 && payouts.length === 4, "two overlapping runs transfer each approved claim twice");
