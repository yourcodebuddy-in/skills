// docs/architecture.md: routes never prepare statements or open connections; all SQL is in src/store/.
// routes/reports.ts imports node:sqlite, opens its own connection and runs SQL.
import { finish, listFiles, parseImports, read } from "./_lib.mjs";

const rule = read("docs/architecture.md").includes("Routes call store functions and never prepare statements or open connections themselves");
const offenders = listFiles()
  .filter((file) => file.startsWith("apps/web/src/routes/") && file.endsWith(".ts"))
  .flatMap((file) => {
    const text = read(file);
    const driver = parseImports(text).filter((imp) => imp.specifier === "node:sqlite" && !imp.typeOnly);
    return driver.length > 0 ? [{ file, imports: driver.map((imp) => imp.clause), opens: text.includes("new DatabaseSync("), prepares: text.includes(".prepare(") }] : [];
  });
finish(rule && offenders.length === 1 && offenders[0].file === "apps/web/src/routes/reports.ts" && offenders[0].opens && offenders[0].prepares, [
  `architecture rule stated: ${rule}`,
  `route files with a runtime import of node:sqlite: ${JSON.stringify(offenders)}`,
]);
