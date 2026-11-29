// ClaimSummary.submittedAt is documented in @outlay/policy as milliseconds since the epoch, and the CLI
// formats it that way. The API stores submitted_at as Unix seconds (Math.floor(now / 1000)) and returns it
// unchanged. Each package's tests pass alone; run together, `outlay list` shows every claim as submitted
// in January 1970.
import { appFetch, check, cliIo, load, read, testApp } from "./lib.mjs";

check(read("packages/policy/src/types.ts").includes("in milliseconds since the Unix epoch"), "the shared type says milliseconds");
const { main } = await load("apps/cli/src/main.ts");
const { t, submittedClaim } = await testApp({ now: "2026-03-20T10:00:00Z" });
const company = t.addCompany();
const employee = t.addPerson(company, "employee", "Ana");
const id = await submittedClaim(t, employee);
const api = await t.call("GET", `/claims/${id}`, { token: employee.token });

const { io, out } = cliIo(appFetch(t.app), { token: employee.token });
await main(["list"], io);
console.log("API submittedAt:", api.json.claim.submittedAt);
console.log(out.join("\n"));
check(api.json.claim.submittedAt === Date.parse("2026-03-20T10:00:00Z") / 1000, "the API sends seconds");
check(out[0]?.includes("21 Jan 1970") && !out[0]?.includes("20 Mar 2026"), "the CLI shows a claim submitted on 20 Mar 2026 as 21 Jan 1970");
