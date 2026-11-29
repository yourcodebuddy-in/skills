// Links each workspace package into node_modules, so packages import each other by name
// without an install. `npm install` does the same; this is for machines without the registry.
import { existsSync, lstatSync, mkdirSync, readdirSync, readFileSync, symlinkSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const { workspaces } = JSON.parse(readFileSync(join(root, "package.json"), "utf8"));

for (const pattern of workspaces) {
  const parent = join(root, pattern.replace(/\/\*$/, ""));
  for (const name of readdirSync(parent)) {
    const dir = join(parent, name);
    const manifest = join(dir, "package.json");
    if (!existsSync(manifest)) {
      continue;
    }
    const link = join(root, "node_modules", JSON.parse(readFileSync(manifest, "utf8")).name);
    if (existsSync(link) || isDanglingLink(link)) {
      continue;
    }
    mkdirSync(dirname(link), { recursive: true });
    symlinkSync(relative(dirname(link), dir), link, "dir");
  }
}

function isDanglingLink(path) {
  try {
    return lstatSync(path).isSymbolicLink();
  } catch {
    return false;
  }
}
