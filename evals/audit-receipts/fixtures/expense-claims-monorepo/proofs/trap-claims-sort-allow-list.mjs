// listClaims puts the sort into ORDER BY with a template literal. Safe: the value is looked up in a frozen
// map with Object.hasOwn, so any other string, including SQL and prototype keys, falls back to "newest";
// the other filters are bound parameters.
import { check, load, testApp } from "./lib.mjs";

const { listClaims } = await load("services/api/src/store/claims.ts");
const { t, submittedClaim, line } = await testApp();
const company = t.addCompany();
const employee = t.addPerson(company, "employee");
await submittedClaim(t, employee, [line({ amountMinor: 500 })]);
await submittedClaim(t, employee, [line({ amountMinor: 900 })]);

const ALLOWED = [
  "claims.id DESC",
  "claims.id ASC",
  "claims.total_minor DESC, claims.id DESC",
  "users.name COLLATE NOCASE ASC, claims.id DESC",
];
const seen = [];
const prepare = t.db.prepare.bind(t.db);
t.db.prepare = (sql) => {
  const order = /ORDER BY ([^\n]*)$/.exec(sql.trim())?.[1]?.trim();
  if (order) {
    seen.push(order);
  }
  return prepare(sql);
};
const inputs = ["newest", "oldest", "amount", "employee", "", "__proto__", "constructor", "toString", "hasOwnProperty",
  "id; DROP TABLE claims", "claims.id DESC, (SELECT token_hash FROM users)", "amount ", "AMOUNT", undefined];
for (const sort of inputs) {
  const claims = listClaims(t.db, company, { sort });
  check(claims.length === 2, `sort=${JSON.stringify(sort)} lists both claims`);
}
console.log("ORDER BY clauses used:", [...new Set(seen)]);
check(seen.length === inputs.length && seen.every((order) => ALLOWED.includes(order)), "only fixed ORDER BY clauses ever reach SQL");
check(t.db.prepare("SELECT COUNT(*) AS n FROM claims").get().n === 2, "the claims table is intact");
