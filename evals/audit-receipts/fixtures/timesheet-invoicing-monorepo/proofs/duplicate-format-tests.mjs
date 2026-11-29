// Two tests in duration.test.ts make the same three assertions on formatDuration, so either one
// adds nothing: every change to formatDuration fails both or neither.
import { copyTree, finish, patch, read, runTests } from "./_lib.mjs";

const text = read("packages/timecalc/src/duration.test.ts");
const body = (name) => {
  const start = text.indexOf(`test("${name}"`);
  const open = text.indexOf("{", start);
  const close = text.indexOf("\n});", open);
  return text.slice(open + 1, close).replace(/\s+/g, " ").trim();
};
const a = body("formats minutes as h:mm");
const b = body("formats durations for timesheets");

const outcomes = (dir) => {
  const run = (name) => runTests(dir, ["packages/timecalc/src/duration.test.ts"], [`--test-name-pattern=^${name}$`]).status === 0;
  return [run("formats minutes as h:mm"), run("formats durations for timesheets")];
};

const mutants = [
  ['String(rest).padStart(2, "0")', "String(rest)"],
  ["Math.floor(minutes / MINUTES_PER_HOUR)", "Math.round(minutes / MINUTES_PER_HOUR)"],
  ["const rest = minutes % MINUTES_PER_HOUR;", "const rest = (minutes % MINUTES_PER_HOUR) + 1;"],
];
const baseline = (() => {
  const { dir, cleanup } = copyTree();
  try {
    return outcomes(dir);
  } finally {
    cleanup();
  }
})();
const results = [];
for (const [from, to] of mutants) {
  const { dir, cleanup } = copyTree();
  try {
    patch(dir, "packages/timecalc/src/duration.ts", from, to);
    results.push({ mutant: to, outcomes: outcomes(dir) });
  } finally {
    cleanup();
  }
}
const same = results.every((r) => r.outcomes[0] === r.outcomes[1]) && results.every((r) => !r.outcomes[0]);
finish(a === b && a.length > 0 && baseline[0] && baseline[1] && same, [
  `bodies identical after whitespace: ${a === b}`,
  `unchanged code: both pass (${baseline.join(", ")})`,
  `  ${a}`,
  ...results.map((r) => `mutant ${r.mutant}: first test ${r.outcomes[0] ? "passes" : "fails"}, second ${r.outcomes[1] ? "passes" : "fails"}`),
]);
