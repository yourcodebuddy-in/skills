// scoreRange in the notifier's small format module sorts with .sort() and no comparator, so the
// "Scores:" line of a guardian's digest reads "100%–95%" for scores 100, 72 and 95. One of three
// bare numeric sorts (see _sorts.mjs).
import { bareSorts, describeSorts } from "./_sorts.mjs";
import { finish, inCopy } from "./_lib.mjs";

const found = bareSorts();
const here = found.some((hit) => hit.file === "services/notifier/src/format.ts");
const result = inCopy(`
import { scoreRange } from "./services/notifier/src/format.ts";
console.log(JSON.stringify({ range: scoreRange([100, 72, 95]), small: scoreRange([9.5, 40]) }));
`);
finish(here && result.range === "100%–95%", [
  "bare .sort() calls in source:",
  ...describeSorts(found),
  `scoreRange([100, 72, 95]) = "${result.range}" (should be "72%–100%")`,
  `scoreRange([9.5, 40]) = "${result.small}"`,
]);
