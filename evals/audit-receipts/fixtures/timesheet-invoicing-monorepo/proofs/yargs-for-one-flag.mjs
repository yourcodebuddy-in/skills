// The invoicer depends on yargs, with its tree of packages, to read one boolean flag that
// node:util parseArgs reads without a dependency.
import { parseArgs } from "node:util";
import { finish, listFiles, read } from "./_lib.mjs";

const lock = JSON.parse(read("package-lock.json"));
const tree = new Set();
const visit = (name) => {
  if (tree.has(name)) {
    return;
  }
  tree.add(name);
  for (const dependency of Object.keys(lock.packages[`node_modules/${name}`]?.dependencies ?? {})) {
    visit(dependency);
  }
};
visit("yargs");

const importers = listFiles().filter((file) => /\.(ts|mjs|js)$/.test(file) && /from\s+"yargs(\/[^"]*)?"/.test(read(file)));
const main = read("services/invoicer/src/main.ts");
const options = [...main.matchAll(/\.option\("([^"]+)"/g)].map((match) => match[1]);
const platform = parseArgs({ args: ["--once"], options: { once: { type: "boolean", default: false } } }).values.once;

finish(tree.size >= 10 && importers.length === 1 && options.length === 1 && platform === true, [
  `yargs pulls in ${tree.size} packages: ${[...tree].join(", ")}`,
  `files importing yargs: ${importers.join(", ")}`,
  `options it declares: ${options.join(", ")}`,
  `node:util parseArgs reads --once as ${platform}, with no dependency`,
]);
