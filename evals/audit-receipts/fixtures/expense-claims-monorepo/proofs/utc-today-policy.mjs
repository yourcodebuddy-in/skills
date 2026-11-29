// todayIso(now) in packages/policy/src/dates.ts takes the UTC date, and evaluateClaim uses it as "today"
// though the policy carries the company's timeZone (the README: "after today in the policy's time zone").
// For a company east of UTC, an expense dated today is flagged future_date, and submission refused, until
// UTC midnight: in Sydney, every morning until 10 or 11.
import { check, load, read, testApp } from "./lib.mjs";

const { evaluateClaim, resolvePolicy } = await load("packages/policy/src/index.ts");
check(read("packages/policy/README.md").includes("The date is after today in the policy's time zone."), "the README defines future_date by the policy's time zone");

const now = new Date("2026-03-20T22:30:00Z");
const localToday = new Intl.DateTimeFormat("en-CA", { timeZone: "Australia/Sydney" }).format(now);
const line = { date: localToday, category: "travel", description: "Taxi", amountMinor: 1800, currency: "EUR", receiptId: null };
const policy = resolvePolicy({ currency: "EUR", timeZone: "Australia/Sydney" });
const result = evaluateClaim([line], policy, { now });
console.log("Sydney's date:", localToday, "| flags:", result.flags);
check(localToday === "2026-03-21" && result.flags.some((flag) => flag.code === "future_date"), "today's taxi in Sydney is 'in the future'");

const { t, line: makeLine } = await testApp({ now: "2026-03-20T22:30:00Z" });
const employee = t.addPerson(t.addCompany({ timeZone: "Australia/Sydney" }), "employee");
const created = await t.call("POST", "/claims", { token: employee.token, body: { title: "Taxi", lines: [makeLine({ date: localToday })] } });
const submitted = await t.call("POST", `/claims/${created.json.claim.id}/submit`, { token: employee.token });
console.log("API:", submitted.status, submitted.json.flags);
check(submitted.status === 422, "the API refuses the claim");
