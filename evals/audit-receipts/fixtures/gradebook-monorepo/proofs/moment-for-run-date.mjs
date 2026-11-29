// The notifier depends on moment-timezone (which pulls in moment): about 7.2 MB unpacked
// (moment-timezone 0.5.46: 2,856,293 bytes, moment 2.30.1: 4,350,323 bytes, from the registry)
// for one call in main.ts that reads today's date and hour in a time zone, which Intl does.
import { finish, inCopy, listFiles, read } from "./_lib.mjs";

const lock = JSON.parse(read("package-lock.json")).packages;
const tree = ["node_modules/moment-timezone", "node_modules/moment"].filter((path) => lock[path]);
const importers = listFiles()
  .filter((file) => file.endsWith(".ts"))
  .filter((file) => read(file).includes('from "moment-timezone"'));
const main = read("services/notifier/src/main.ts");
const calls = main.match(/moment\.\w+\(/g) ?? [];
const intl = inCopy(`
const zone = "Europe/London";
const at = new Date("2026-03-29T16:30:00Z");
const parts = Object.fromEntries(new Intl.DateTimeFormat("en-CA", { timeZone: zone, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", hourCycle: "h23" }).formatToParts(at).map((p) => [p.type, p.value]));
console.log(JSON.stringify({ date: parts.year + "-" + parts.month + "-" + parts.day, hour: Number(parts.hour) }));
`);
finish(tree.length === 2 && importers.length === 1 && importers[0] === "services/notifier/src/main.ts" && calls.length === 1 && intl.hour === 17, [
  `lockfile: ${tree.map((path) => `${path}@${lock[path].version}`).join(", ")} (about 7.2 MB unpacked)`,
  `files importing moment-timezone: ${importers.join(", ")}`,
  `moment calls in main.ts: ${calls.join(", ")} then .format("YYYY-MM-DD") and .hour()`,
  `Intl.DateTimeFormat gives the same: ${intl.date} hour ${intl.hour} in Europe/London`,
]);
