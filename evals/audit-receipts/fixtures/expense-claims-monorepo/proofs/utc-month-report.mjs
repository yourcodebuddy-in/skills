// GET /reports/monthly without ?month uses ctx.now().toISOString().slice(0, 7), the UTC month, though each
// company has a time_zone. For a Berlin company in the first hour or two of a month, the report's
// "current month" is still last month.
import { check, testApp } from "./lib.mjs";

const { t } = await testApp({ now: "2026-03-31T22:30:00Z" });
const manager = t.addPerson(t.addCompany({ timeZone: "Europe/Berlin" }), "manager");
const res = await t.call("GET", "/reports/monthly", { token: manager.token });
const local = new Intl.DateTimeFormat("en-CA", { timeZone: "Europe/Berlin" }).format(new Date("2026-03-31T22:30:00Z"));
console.log("company's date:", local, "| report month:", res.json.month);
check(local === "2026-04-01" && res.json.month === "2026-03", "on 1 April in Berlin the report shows March");
