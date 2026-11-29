// DELETE /claims/:id only marks the claim deleted and leaves its receipt rows and files. That looks like a
// leak, but ADR 0003 decided it (tax authorities may ask for receipts of deleted claims for seven years),
// and the claim disappears from the API for everyone.
import { existsSync } from "node:fs";
import { check, load, read, testApp } from "./lib.mjs";

const { receiptPath } = await load("services/api/src/store/receipts.ts");
check(read("docs/adr/0003-keep-receipts-for-seven-years.md").includes("It doesn't remove the claim's\n  rows or its receipt files."), "ADR 0003 records the decision");
const { t, line } = await testApp();
const company = t.addCompany();
const employee = t.addPerson(company, "employee");
const manager = t.addPerson(company, "manager");
const id = (await t.call("POST", "/claims", { token: employee.token, body: { title: "x", lines: [line()] } })).json.claim.id;
const receipt = (await t.call("POST", `/claims/${id}/receipts?line=1`, {
  token: employee.token,
  body: Buffer.from("kept bytes"),
  headers: { "content-type": "application/pdf" },
})).json.receipt;
const deleted = await t.call("DELETE", `/claims/${id}`, { token: employee.token });
const row = t.db.prepare("SELECT sha256 FROM receipts WHERE id = ?").get(receipt.id);
const claim = t.db.prepare("SELECT status, deleted_at FROM claims WHERE id = ?").get(id);
check(deleted.status === 204 && claim.status === "deleted" && claim.deleted_at, "the claim is marked deleted");
check(Boolean(row) && existsSync(receiptPath(t.receiptsDir, row.sha256)), "its receipt row and file are kept, as decided");
for (const person of [employee, manager]) {
  check((await t.call("GET", `/claims/${id}/receipts/${receipt.id}`, { token: person.token })).status === 404, "the deleted claim's receipt isn't served through it");
}
const history = t.db.prepare("SELECT kind FROM claim_events WHERE claim_id = ? ORDER BY id").all(id).map((r) => r.kind);
check(history.at(-1) === "deleted", "the deletion is in the history");
