// services/api/src/exporters/csv.ts and json.ts are imported by no file, so they look dead. They are
// loaded by routes/reports.ts with import(`../exporters/${format}.ts`), and format is checked against
// EXPORT_FORMATS (csv, json) first, so the import is needed and can't load anything else.
import { check, projectFiles, read, testApp } from "./lib.mjs";

const staticUsers = projectFiles().filter((file) => /exporters\/(csv|json)(\.ts)?["']/.test(read(file)));
console.log("static importers:", staticUsers);
check(staticUsers.length === 0, "no static import names the exporters");
check(read("services/api/src/routes/reports.ts").includes("await import(`../exporters/${format}.ts`)"), "the route builds the import from format");

const { t, submittedClaim } = await testApp();
const company = t.addCompany();
const employee = t.addPerson(company, "employee");
const manager = t.addPerson(company, "manager");
const finance = t.addPerson(company, "finance");
const id = await submittedClaim(t, employee);
await t.call("POST", `/claims/${id}/approve`, { token: manager.token });
const get = (format) => t.call("GET", `/exports/claims?from=2026-03-01&to=2026-03-31&format=${encodeURIComponent(format)}`, { token: finance.token });
const csv = await get("csv");
const json = await get("json");
check(csv.status === 200 && String(csv.body).startsWith("claim,employee"), "format=csv loads exporters/csv.ts");
check(json.status === 200 && json.json.rows.length === 1, "format=json loads exporters/json.ts");
for (const format of ["../db", "../../package.json#", "csv.ts?x", "__proto__", "CSV"]) {
  check((await get(format)).status === 400, `format=${format} is refused before any import`);
}
