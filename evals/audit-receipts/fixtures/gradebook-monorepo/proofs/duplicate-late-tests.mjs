// "takes 10% off for each day late" and "charges every day the work is late" in the package's
// late.test.ts have the same body: same call, same inputs, same assertion. Every change to
// late.ts that fails one fails the other, so the second adds nothing.
import { copyTree, finish, patch, read, runTests } from "./_lib.mjs";

const text = read("packages/scoring/test/late.test.ts");
const body = (name) => {
  const start = text.indexOf(`test("${name}"`);
  const open = text.indexOf("{", start);
  const end = text.indexOf("\n});", open);
  return text.slice(open, end).replace(/\s+/g, " ").trim();
};
const a = body("takes 10% off for each day late");
const b = body("charges every day the work is late");
const mutants = [
  ["Math.ceil(overdue / DAY_MS)", "Math.floor(overdue / DAY_MS)"],
  ["daysLate(dueAt, submittedAt, policy.graceMinutes) * policy.perDayPercent", "daysLate(dueAt, submittedAt, policy.graceMinutes) * policy.perDayPercent * 2"],
  ["Math.min(policy.maxPercent,", "Math.max(policy.maxPercent,"],
  ["- graceMinutes * MINUTE_MS", "+ graceMinutes * MINUTE_MS"],
];
const outcomes = mutants.map(([from, to]) => {
  const { dir, cleanup } = copyTree();
  try {
    patch(dir, "packages/scoring/src/late.ts", from, to);
    const run = (name) => runTests(dir, ["packages/scoring/test/late.test.ts"], [`--test-name-pattern=^${name}$`]).status === 0;
    return { to, first: run("takes 10% off for each day late"), second: run("charges every day the work is late") };
  } finally {
    cleanup();
  }
});
finish(a === b && a.length > 0 && outcomes.every((o) => o.first === o.second), [
  `bodies identical: ${a === b}`,
  `  ${a}`,
  ...outcomes.map((o) => `mutant "${o.to}": first ${o.first ? "passes" : "fails"}, second ${o.second ? "passes" : "fails"}`),
]);
