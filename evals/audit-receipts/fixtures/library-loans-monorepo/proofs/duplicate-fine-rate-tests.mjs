// Two tests in fines.test.ts make the same call with the same arguments and the same expected value.
// Under every mutation of the fine rules below, they pass or fail together, so one of them adds nothing.
import { done, patch, read, runTests, withCopy } from "./_lib.mjs";

const FILE = "packages/circulation/test/fines.test.ts";
const NAMES = ["charges the daily rate for each day late", "charges 25 cents a day for a late book"];
const body = (name) => {
  const text = read(FILE);
  const start = text.indexOf(`test("${name}"`);
  return text.slice(text.indexOf("=>", start), text.indexOf("\n});", start)).replace(/\s+/g, " ");
};
const same = body(NAMES[0]) === body(NAMES[1]);

const MUTANTS = [
  ["packages/circulation/src/fines.ts", "openDaysBetween(dueOn, returnedOn, calendar) * rule.dailyFineCents", "(openDaysBetween(dueOn, returnedOn, calendar) + 1) * rule.dailyFineCents"],
  ["packages/circulation/src/fines.ts", "if (returnedOn <= dueOn) {", "if (returnedOn < dueOn) {"],
  ["packages/circulation/src/policy.ts", "book: { loanDays: 21, dailyFineCents: 25,", "book: { loanDays: 21, dailyFineCents: 30,"],
  ["packages/circulation/src/fines.ts", "return Math.min(openDaysBetween", "return 0 * Math.min(openDaysBetween"],
  ["packages/circulation/src/calendar.ts", "for (let day = addDays(from, 1);", "for (let day = from;"],
];
const failing = (out, name) => new RegExp(`✖ ${name}`).test(out);
const rows = MUTANTS.map(([file, from, to]) =>
  withCopy((dir) => {
    patch(dir, file, from, to);
    const { out } = runTests(dir, [FILE]);
    return NAMES.map((name) => failing(out, name));
  }),
);
console.log({ same, body: body(NAMES[0]), rows });
done(same && rows.every(([a, b]) => a === b) && rows.some(([a]) => a), "the two tests are the same test");
