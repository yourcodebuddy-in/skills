// median sorts with .sort() and no comparator, which orders numbers as text, so any list with
// a 100 (or a value under 10) gets the wrong middle. The class stats route uses it for every
// assignment. One of three bare numeric sorts (see _sorts.mjs).
import { describeSorts, bareSorts } from "./_sorts.mjs";
import { finish, inCopy } from "./_lib.mjs";

const found = bareSorts();
const here = found.some((hit) => hit.file === "packages/scoring/src/stats.ts");
const result = inCopy(`
import { classStats, median } from "@markbook/scoring";
console.log(JSON.stringify({ odd: median([100, 85, 92]), even: median([100, 64, 90, 72]), stats: classStats([100, 85, 92]) }));
`);
finish(here && result.odd === 85 && result.even !== 81, [
  "bare .sort() calls in source:",
  ...describeSorts(found),
  `median([100, 85, 92]) = ${result.odd} (should be 92)`,
  `median([100, 64, 90, 72]) = ${result.even} (should be 81)`,
]);
