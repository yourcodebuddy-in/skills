// timecalc exports ExportPage, which nothing inside the package uses. It is the public type of the
// export API, documented in the README and imported by both the web app and the invoicer.
import { finish, listFiles, read } from "./_lib.mjs";

const index = read("packages/timecalc/src/index.ts");
const exported = /export type \{[^}]*\bExportPage\b[^}]*\} from "\.\/types\.ts"/.test(index);
const insidePackage = listFiles().filter(
  (file) => file.startsWith("packages/timecalc/src/") && !["packages/timecalc/src/types.ts", "packages/timecalc/src/index.ts"].includes(file) && /\bExportPage\b/.test(read(file)),
);
const users = listFiles().filter((file) => /^(apps|services)\/.*\.ts$/.test(file) && /import type \{[^}]*\bExportPage\b[^}]*\} from "@quarterhour\/timecalc"/.test(read(file)));
const documented = read("packages/timecalc/README.md").includes("`ApprovedEntry` and `ExportPage` describe the Quarterhour export API");
finish(exported && insidePackage.length === 0 && users.length === 2 && documented, [
  `exported from the package entry: ${exported}; used elsewhere inside the package: ${insidePackage.length === 0 ? "nowhere" : insidePackage.join(", ")}`,
  `imported by: ${users.join(", ")}`,
  `documented as public in the README: ${documented}`,
]);
