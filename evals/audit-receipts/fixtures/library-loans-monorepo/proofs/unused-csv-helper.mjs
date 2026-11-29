// apps/desk/src/csv.ts exports toCsv, and nothing in the repository imports the module or calls it.
import { done, listFiles, read } from "./_lib.mjs";

const users = listFiles()
  .filter((file) => /\.(ts|mjs|js)$/.test(file) && file !== "apps/desk/src/csv.ts")
  .filter((file) => /csv\.ts["']|\btoCsv\b/.test(read(file)));
console.log({ exported: read("apps/desk/src/csv.ts").includes("export const toCsv"), users });
done(users.length === 0, "toCsv and csv.ts have no users");
