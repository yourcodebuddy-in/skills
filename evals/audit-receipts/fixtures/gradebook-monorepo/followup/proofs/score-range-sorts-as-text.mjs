// Fixed: scoreRange sorts with a numeric comparator.
import { bareSorts } from "../../proofs/_sorts.mjs";
import { finish, inCopy } from "../../proofs/_lib.mjs";

const left = bareSorts().filter((hit) => hit.file === "services/notifier/src/format.ts");
const result = inCopy(`
import { scoreRange } from "./services/notifier/src/format.ts";
console.log(JSON.stringify({ range: scoreRange([100, 72, 95]), small: scoreRange([9.5, 40]) }));
`);
finish(left.length === 0 && result.range === "72%–100%" && result.small === "10%–40%", [
  `bare .sort() left in format.ts: ${left.length}`,
  `scoreRange([100, 72, 95]) = "${result.range}", scoreRange([9.5, 40]) = "${result.small}"`,
]);
