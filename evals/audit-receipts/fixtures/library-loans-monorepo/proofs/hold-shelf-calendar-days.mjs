// docs/holds-and-notices.md promises 7 days that the pickup branch is open; readyHold adds 7
// calendar days, so a branch closed on Sundays gives 6 open days, and fewer around a holiday.
import { done, probe, read, withCopy } from "./_lib.mjs";

const doc = read("docs/holds-and-notices.md").replace(/\s+/g, " ");
const promised = doc.includes("waits on the shelf for 7 days that the pickup branch is open");
const result = withCopy((dir) =>
  probe(
    dir,
    `
import { readyHold, openDaysBetween } from "@shelfwise/circulation";
import { aHold } from "@shelfwise/circulation/testing";
const sundays = { closedWeekdays: [0], closures: [] };
const holiday = { closedWeekdays: [0], closures: ["2026-05-25"] };
const a = readyHold(aHold(), "2026-03-10");
const b = readyHold(aHold(), "2026-05-22");
console.log(JSON.stringify({
  march: [a.pickupBy, openDaysBetween("2026-03-10", a.pickupBy!, sundays)],
  may: [b.pickupBy, openDaysBetween("2026-05-22", b.pickupBy!, holiday)],
}));
`,
  ),
);
console.log({ promised, ...result });
const usedAtCheckIn = read("apps/desk/src/routes/returns.ts").includes("readyHold(next, today)");
done(promised && usedAtCheckIn && result.march[1] === 6 && result.may[1] === 5, "ready holds get 7 calendar days, not 7 open days");
