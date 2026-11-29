// Links each workspace into node_modules so packages import each other by name, without an install.
// Run from the repository root. Safe to run more than once.
import { existsSync, lstatSync, mkdirSync, readFileSync, readdirSync, rmSync, symlinkSync } from "node:fs";
import { dirname, join, relative } from "node:path";

const root = process.cwd();
const { workspaces } = JSON.parse(readFileSync(join(root, "package.json"), "utf8"));

const folders = workspaces.flatMap((pattern) => {
  const parent = pattern.replace(/\/\*$/, "");
  if (!existsSync(join(root, parent))) {
    return [];
  }
  return readdirSync(join(root, parent))
    .map((name) => join(parent, name))
    .filter((folder) => existsSync(join(root, folder, "package.json")));
});

for (const folder of folders) {
  const { name } = JSON.parse(readFileSync(join(root, folder, "package.json"), "utf8"));
  const link = join(root, "node_modules", name);
  mkdirSync(dirname(link), { recursive: true });
  if (existsSync(link) || lstatSync(link, { throwIfNoEntry: false })) {
    rmSync(link, { recursive: true, force: true });
  }
  symlinkSync(relative(dirname(link), join(root, folder)), link, "dir");
}

console.log(`linked ${folders.length} workspaces`);
