// What counts toward a claim's total is written twice: claimTotal() in store/claims.ts skips removed
// lines (and is what payouts pay), while categoryTotals() in store/reports.ts sums every line of approved
// and paid claims, removed ones included. After a manager removes a line, the monthly report shows more
// spending than was approved or paid.
import { check, load, testApp } from "./lib.mjs";

const { runPayouts } = await load("services/api/src/payouts/run.ts");
const { t, line, submittedClaim } = await testApp();
const company = t.addCompany();
const employee = t.addPerson(company, "employee");
const manager = t.addPerson(company, "manager");
const id = await submittedClaim(t, employee, [line({ amountMinor: 1800 }), line({ amountMinor: 700, description: "Snacks" })]);
await t.call("POST", `/claims/${id}/lines/2/remove`, { token: manager.token, body: { reason: "Personal" } });
await t.call("POST", `/claims/${id}/approve`, { token: manager.token });
await runPayouts(t.ctx);

const claim = (await t.call("GET", `/claims/${id}`, { token: manager.token })).json.claim;
const report = (await t.call("GET", "/reports/monthly?month=2026-03", { token: manager.token })).json;
const paid = t.db.prepare("SELECT SUM(amount_minor) AS paid FROM payouts").get().paid;
console.log("claim total:", claim.totalMinor, "| paid:", paid, "| report total:", report.totalMinor, report.categories);
check(claim.totalMinor === 1800 && paid === 1800, "the claim and the payout leave the removed line out");
check(report.totalMinor === 2500, "the monthly report counts the removed line");
