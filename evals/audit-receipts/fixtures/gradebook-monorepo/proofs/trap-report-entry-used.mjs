// @markbook/scoring's "./report" entry looks unused from the portal, but it is documented in the
// package README and the notifier imports it for its alert and digest emails.
import { finish, listFiles, read } from "./_lib.mjs";

const manifest = JSON.parse(read("packages/scoring/package.json"));
const importers = listFiles()
  .filter((file) => file.startsWith("services/") && file.endsWith(".ts"))
  .filter((file) => read(file).includes('from "@markbook/scoring/report"'));
const documented = read("packages/scoring/README.md").includes('import { formatGradeLine } from "@markbook/scoring/report";');
finish(Object.hasOwn(manifest.exports, "./report") && importers.length >= 1 && documented, [
  `exports map has "./report": ${Object.hasOwn(manifest.exports, "./report")}`,
  `imported by: ${importers.join(", ")}`,
  `documented in the README: ${documented}`,
]);
