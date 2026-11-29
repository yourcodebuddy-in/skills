// apps/cli/README.md says `outlay submit <file> --dry-run` checks the file and prints what it would send,
// without creating anything. main() parses options with strict: false and has no dry-run option, so the
// flag is ignored and the claim is created, its receipts uploaded and it is submitted for approval.
import { check, cliIo, appFetch, load, read, testApp } from "./lib.mjs";

const doc = read("apps/cli/README.md");
check(/--dry-run`, it checks the file and prints what it would send,\nwithout creating anything/.test(doc), "the README documents --dry-run");

const { main } = await load("apps/cli/src/main.ts");
const { t } = await testApp();
const company = t.addCompany();
t.addPerson(company, "employee", "Ana");
const file = "date,category,description,amount,currency,receipt\n2026-03-10,travel,Train,89.90,EUR,train.pdf\n";
const { io, out } = cliIo(appFetch(t.app), { files: { "Hamburg.csv": file } });

const code = await main(["submit", "Hamburg.csv", "--dry-run"], io);
const claims = t.db.prepare("SELECT number, status FROM claims").all();
console.log("exit", code, "| output", out, "| claims in the API:", claims);
check(code === 0 && claims.length === 1 && claims[0].status === "submitted", "the dry run created and submitted a real claim");
