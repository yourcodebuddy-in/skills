// The library README, the root README and docs promise that claims of 500.00 or more need a second
// approval from finance (secondApprovalFromMinor defaults to 50000). defaultPolicy sets 500_000 (5,000.00),
// so for every company on the default policy a claim between 500.00 and 4,999.99 is approved and paid on
// one manager's approval.
import { check, load, read, testApp } from "./lib.mjs";

const { defaultPolicy } = await load("packages/policy/src/defaults.ts");
const { runPayouts } = await load("services/api/src/payouts/run.ts");

const libraryDoc = read("packages/policy/README.md");
const rootDoc = read("README.md");
check(/`secondApprovalFromMinor` \| `50000` \| Claims of 500\.00 or more need a second approval/.test(libraryDoc), "the library README documents a default of 50000 (500.00)");
check(rootDoc.includes("Claims of 500.00 or more also\n   need a second approval from someone in finance"), "the README promises a second approval from 500.00");
check(defaultPolicy.secondApprovalFromMinor === 500_000, `defaultPolicy.secondApprovalFromMinor is ${defaultPolicy.secondApprovalFromMinor}`);

const { t, line } = await testApp();
const company = t.addCompany();
const employee = t.addPerson(company, "employee");
const manager = t.addPerson(company, "manager");
const created = await t.call("POST", "/claims", {
  token: employee.token,
  body: { title: "Laptop", lines: [line({ category: "equipment", amountMinor: 120_000 })] },
});
const id = created.json.claim.id;
await t.call("POST", `/claims/${id}/receipts?line=1`, {
  token: employee.token,
  body: Buffer.from("%PDF invoice"),
  headers: { "content-type": "application/pdf" },
});
await t.call("POST", `/claims/${id}/submit`, { token: employee.token });
const approved = await t.call("POST", `/claims/${id}/approve`, { token: manager.token });
const run = await runPayouts(t.ctx);
console.log("after one manager approval:", approved.json.claim.status, approved.json.claim.approvalsRequired, "| payout run:", run);
check(approved.json.claim.status === "approved" && run.paid === 1, "a 1,200.00 claim is approved and paid with one approval and none from finance");
