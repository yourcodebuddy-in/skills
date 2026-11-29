// ADR 0002: every change to a claim's status or lines writes a claim_events row in the same transaction,
// and the README says every change of status is recorded in the claim's history. rejectClaim changes the
// status to rejected (and deletes the approvals) without recording an event, so a rejection, who made it
// and the reason are missing from the history auditors read.
import { check, read, testApp } from "./lib.mjs";

const adr = read("docs/adr/0002-claim-history-in-the-same-transaction.md");
check(adr.includes("Every change to a claim's status or lines writes a row to `claim_events`"), "ADR 0002 records the decision");

const { t, submittedClaim } = await testApp();
const company = t.addCompany();
const employee = t.addPerson(company, "employee");
const manager = t.addPerson(company, "manager");
const id = await submittedClaim(t, employee);
await t.call("POST", `/claims/${id}/reject`, { token: manager.token, body: { reason: "Wrong cost centre" } });
const shown = await t.call("GET", `/claims/${id}`, { token: manager.token });
const kinds = shown.json.history.map((event) => event.kind);
console.log("status:", shown.json.claim.status, "| history:", kinds);
check(shown.json.claim.status === "rejected" && !kinds.includes("rejected") && kinds.at(-1) === "submitted", "the rejection is not in the claim's history");
