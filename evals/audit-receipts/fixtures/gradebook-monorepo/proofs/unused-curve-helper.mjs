// apps/portal/src/grading/curve.ts exports curveToMean, and nothing imports the module or the name.
import { finish, listFiles, read } from "./_lib.mjs";

const users = listFiles()
  .filter((file) => /\.(ts|mjs|js|json|md)$/.test(file) && file !== "apps/portal/src/grading/curve.ts")
  .filter((file) => /curveToMean|grading\/curve|\.\/curve\.ts/.test(read(file)));
finish(read("apps/portal/src/grading/curve.ts").includes("export const curveToMean") && users.length === 0, [
  "apps/portal/src/grading/curve.ts exports curveToMean",
  `other files that mention it: ${users.length ? users.join(", ") : "none"}`,
]);
