// Weeks are documented as Monday to Sunday, but startOfWeek puts a Sunday into the following week.
import { pathToFileURL } from "node:url";
import { join } from "node:path";
import { finish, read, root } from "./_lib.mjs";

const { startOfWeek, weekDays } = await import(pathToFileURL(join(root, "packages/timecalc/src/week.ts")).href);
const readme = read("packages/timecalc/README.md");
const promised = readme.includes("Weeks run Monday to Sunday");
const sunday = "2026-03-15";
const days = weekDays("2026-03-09");
const got = startOfWeek(sunday);
const ok = promised && days.includes(sunday) && got === "2026-03-16";
finish(ok, [
  `README promises Monday-to-Sunday weeks: ${promised}`,
  `weekDays("2026-03-09") ends with ${days.at(-1)}`,
  `startOfWeek("${sunday}") (a Sunday) = ${got}, expected 2026-03-09`,
  "So the web app files Sunday entries under the next week's timesheet (entries.week_start), where that week's page doesn't show them as one of its days.",
]);
