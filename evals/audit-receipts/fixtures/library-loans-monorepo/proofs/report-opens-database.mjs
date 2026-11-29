// docs/architecture.md: routes don't run SQL or open the database; only src/store/ and src/db.ts touch
// SQLite. routes/reports.ts imports node:sqlite, opens its own connection and runs its own query.
import { done, listFiles, read } from "./_lib.mjs";

const rule = read("docs/architecture.md").includes("Routes don't run SQL or open the database");
const IMPORT = /^import\s+(type\s+)?[^;]*?from\s+["']([^"']+)["']/gm;
const offenders = listFiles()
  .filter((file) => file.startsWith("apps/desk/src/routes/"))
  .flatMap((file) =>
    [...read(file).matchAll(IMPORT)]
      .filter(([, type, target]) => !type && (target === "node:sqlite" || target.endsWith("/db.ts")))
      .map(([, , target]) => `${file} -> ${target}`),
  );
const queries = read("apps/desk/src/routes/reports.ts").includes(".prepare(");
console.log({ rule, offenders, queries });
done(rule && queries && offenders.includes("apps/desk/src/routes/reports.ts -> node:sqlite"), "a route reaches around the store to the database driver");
