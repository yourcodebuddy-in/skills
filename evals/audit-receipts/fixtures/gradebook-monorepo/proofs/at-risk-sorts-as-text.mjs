// atRiskCutoff sorts class averages with .sort() and no comparator (text order). In a class
// of nine with one student at 100, "100" sorts first, the cutoff becomes 100, and the whole
// class is listed as at risk. One of three bare numeric sorts (see _sorts.mjs).
import { bareSorts, describeSorts } from "./_sorts.mjs";
import { finish, inCopy } from "./_lib.mjs";

const found = bareSorts();
const here = found.some((hit) => hit.file === "apps/portal/src/grading/at-risk.ts");
const result = inCopy(`
import { atRiskCutoff, atRiskStudents } from "./apps/portal/src/grading/at-risk.ts";
const averages = [100, 95, 91, 88, 84, 79, 73, 66, 52];
const rows = averages.map((average, i) => ({ student: { studentNumber: "S-" + i, name: "S" + i }, cells: [], average }));
console.log(JSON.stringify({ cutoff: atRiskCutoff(averages), listed: atRiskStudents(rows).map((s) => s.average) }));
`);
finish(here && result.cutoff === 100 && result.listed.length === 9, [
  "bare .sort() calls in source:",
  ...describeSorts(found),
  `averages 100, 95, 91, 88, 84, 79, 73, 66, 52: cutoff ${result.cutoff} (should be 52)`,
  `listed as at risk: ${result.listed.join(", ")}`,
]);
