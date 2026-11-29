// packages/policy/src/index.ts re-exports all of csv.ts with `export *`, so the internal helpers
// splitCsvLine, unquote and escapeCsvField become public API of @outlay/policy (semver-bound), though the
// README documents only parseCsv and toCsv and nothing outside the package uses them.
import { check, load, projectFiles, read } from "./lib.mjs";

const index = read("packages/policy/src/index.ts");
check(index.includes('export * from "./csv.ts";'), "index.ts re-exports all of csv.ts");
const api = await load("packages/policy/src/index.ts");
const helpers = ["splitCsvLine", "unquote", "escapeCsvField"];
check(helpers.every((name) => typeof api[name] === "function"), `the package exports ${helpers.join(", ")}`);
const readme = read("packages/policy/README.md");
check(helpers.every((name) => !readme.includes(name)), "the README doesn't document them");
const outside = projectFiles()
  .filter((file) => !file.startsWith("packages/policy/") && /\.(ts|mjs|js)$/.test(file))
  .filter((file) => helpers.some((name) => new RegExp(`\\b${name}\\b`).test(read(file))));
console.log("files outside the package using them:", outside);
check(outside.length === 0, "nothing outside packages/policy uses them");
