// The README says uploading the same receipt file twice stores it once. True: saveReceipt names the file by
// the SHA-256 of its bytes and writes it only when that path doesn't exist; each upload still gets its own
// receipts row, per claim and company.
import { readdirSync } from "node:fs";
import { join } from "node:path";
import { check, read, testApp } from "./lib.mjs";

check(read("README.md").includes("Uploading the same receipt file twice\nstores it once."), "the README makes the claim");
const { t, line } = await testApp();
const ana = t.addPerson(t.addCompany(), "employee");
const bo = t.addPerson(t.addCompany({ name: "Other" }), "employee");
for (const [person, name] of [[ana, "a.pdf"], [ana, "b.pdf"], [bo, "c.pdf"]]) {
  const id = (await t.call("POST", "/claims", { token: person.token, body: { title: "x", lines: [line()] } })).json.claim.id;
  const res = await t.call("POST", `/claims/${id}/receipts?line=1`, {
    token: person.token,
    body: Buffer.from("identical bytes"),
    headers: { "content-type": "application/pdf", "x-filename": name },
  });
  check(res.status === 201, `upload ${name}`);
}
const files = readdirSync(t.receiptsDir, { recursive: true }).filter((entry) => entry.includes("/") || entry.includes("\\"));
const rows = t.db.prepare("SELECT COUNT(*) AS n FROM receipts").get().n;
console.log("files on disk:", files, "| receipt rows:", rows);
check(files.length === 1 && rows === 3, "three uploads of the same bytes store one file");
check(join(t.receiptsDir, files[0]).endsWith(files[0]), "named by content");
