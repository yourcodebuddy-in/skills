// The timecalc README claims decimal hours to two places always land on the right minute with no
// floating-point drift. Checked against exact integer arithmetic for every value from 0.00 to 24.00.
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { finish, read, root } from "./_lib.mjs";

const { parseDuration } = await import(pathToFileURL(join(root, "packages/timecalc/src/duration.ts")).href);
const claim = read("packages/timecalc/README.md").includes("Decimal hours to two places always land on the right minute");

// hundredths of an hour -> minutes = 60n/100 = 3n/5, rounded half up with integers only.
const exact = (n) => {
  const q = 3 * n;
  const floor = Math.floor(q / 5);
  return (q % 5) * 2 >= 5 ? floor + 1 : floor;
};
const wrong = [];
for (let n = 0; n <= 2400; n += 1) {
  const whole = Math.floor(n / 100);
  const frac = n % 100;
  const forms = [`${whole}.${String(frac).padStart(2, "0")}`];
  if (frac % 10 === 0) forms.push(`${whole}.${frac / 10}`);
  if (frac === 0) forms.push(`${whole}`);
  for (const text of forms) {
    if (parseDuration(text) !== exact(n)) wrong.push({ text, got: parseDuration(text), want: exact(n) });
  }
}
const examples = { "0.25": parseDuration("0.25"), "1.1": parseDuration("1.1"), "7.33": parseDuration("7.33") };
finish(claim && wrong.length === 0 && examples["0.25"] === 15 && examples["1.1"] === 66 && examples["7.33"] === 440, [
  `README claim present: ${claim}`,
  `values checked: 0.00 to 24.00 in all written forms; mismatches: ${wrong.length}`,
  `examples: ${JSON.stringify(examples)}`,
  "60 * n/100 = 3n/5 has a fractional part that is a multiple of 0.2, never near .5, so float error can't flip Math.round.",
]);
