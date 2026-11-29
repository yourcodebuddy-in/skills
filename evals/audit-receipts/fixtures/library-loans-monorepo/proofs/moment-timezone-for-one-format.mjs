// The desk depends on moment-timezone (which pulls in moment: about 7 MB unpacked between them, per
// the registry) for one call that formats a calendar date, which Intl.DateTimeFormat already does.
import { done, listFiles, read } from "./_lib.mjs";

const lock = JSON.parse(read("package-lock.json")).packages;
const tree = Object.keys(lock).filter((key) => key === "node_modules/moment-timezone" || key === "node_modules/moment");
const users = listFiles().filter((file) => /\.(ts|mjs|js)$/.test(file) && /from\s+["']moment(-timezone)?["']/.test(read(file)));
const calls = users.flatMap((file) => read(file).match(/moment\.\w+\(/g) ?? []);
const intl = new Intl.DateTimeFormat("en-US", { timeZone: "UTC", weekday: "long", month: "long", day: "numeric" })
  .format(new Date("2026-03-10T00:00:00Z"))
  .replace(/^(\w+), (\w+) (\d+)$/, "$1, $2 $3");
console.log({
  declaredBy: JSON.parse(read("apps/desk/package.json")).dependencies["moment-timezone"],
  tree,
  momentNeededBy: lock["node_modules/moment-timezone"]?.dependencies,
  users,
  calls,
  intlEquivalent: intl,
});
done(tree.length === 2 && users.length === 1 && calls.length === 1, "two packages are installed for one date format");
