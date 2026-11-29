// execa is a root devDependency that brings a tree of packages (per package-lock.json), and it is used for
// one thing: one import and one call in scripts/publish-policy.mjs to run `npm publish`, which
// node:child_process (spawnSync with stdio: "inherit") does in a line.
import { check, projectFiles, read } from "./lib.mjs";

const lock = JSON.parse(read("package-lock.json"));
const tree = new Set();
const visit = (name) => {
  const key = `node_modules/${name}`;
  if (tree.has(key) || !lock.packages[key]) {
    return;
  }
  tree.add(key);
  for (const dep of Object.keys(lock.packages[key].dependencies ?? {})) {
    visit(dep);
  }
};
visit("execa");
const nested = Object.keys(lock.packages).filter((key) => key.startsWith("node_modules/npm-run-path/node_modules/"));
console.log(`execa brings ${tree.size - 1 + nested.length} packages:`, [...tree].slice(1).map((k) => k.slice(13)).join(", "));
check(tree.size - 1 >= 15, "execa's tree in the lockfile has at least 15 packages");

const code = projectFiles().filter((file) => /\.(ts|mjs|js)$/.test(file));
const imports = code.filter((file) => /from\s+["']execa["']/.test(read(file)));
const calls = code.flatMap((file) => [...read(file).matchAll(/\bexeca\(/g)].map(() => file));
console.log("imports:", imports, "| calls:", calls);
check(imports.length === 1 && calls.length === 1 && imports[0] === "scripts/publish-policy.mjs", "one import and one call, to run npm publish");
