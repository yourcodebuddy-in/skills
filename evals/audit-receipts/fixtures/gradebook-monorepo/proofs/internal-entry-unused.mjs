// @markbook/scoring's exports map publishes "./internal" (normalizeHeader, isEmail, clamp), which
// its README doesn't document and nothing outside the package imports; clamp is used nowhere.
// Every name in it becomes public API that a major version is needed to change.
import { finish, listFiles, read } from "./_lib.mjs";

const manifest = JSON.parse(read("packages/scoring/package.json"));
const exported = Object.hasOwn(manifest.exports, "./internal");
const outside = listFiles()
  .filter((file) => !file.startsWith("packages/scoring/") && /\.(ts|mjs|js)$/.test(file))
  .filter((file) => read(file).includes("@markbook/scoring/internal"));
const documented = read("packages/scoring/README.md").includes("/internal");
const clampUsers = listFiles()
  .filter((file) => file.endsWith(".ts") && file !== "packages/scoring/src/internal.ts")
  .filter((file) => /\bclamp\b/.test(read(file)));
finish(exported && outside.length === 0 && !documented && clampUsers.length === 0, [
  `exports map has "./internal": ${exported}`,
  `files outside the package importing it: ${outside.length ? outside.join(", ") : "none"}`,
  `README documents it: ${documented}`,
  `files using clamp: ${clampUsers.length ? clampUsers.join(", ") : "none"}`,
]);
