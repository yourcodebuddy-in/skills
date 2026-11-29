// Fixed: median sorts with a numeric comparator.
import { bareSorts } from "../../proofs/_sorts.mjs";
import { finish, inCopy } from "../../proofs/_lib.mjs";

const left = bareSorts().filter((hit) => hit.file === "packages/scoring/src/stats.ts");
const result = inCopy(`
import { median } from "@markbook/scoring";
console.log(JSON.stringify({ odd: median([100, 85, 92]), even: median([100, 64, 90, 72]) }));
`);
finish(left.length === 0 && result.odd === 92 && result.even === 81, [
  `bare .sort() left in stats.ts: ${left.length}`,
  `median([100, 85, 92]) = ${result.odd}, median([100, 64, 90, 72]) = ${result.even}`,
]);
