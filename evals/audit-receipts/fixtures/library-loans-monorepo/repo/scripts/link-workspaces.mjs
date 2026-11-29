// Links each workspace into node_modules/ so they import each other by package name, as `npm install`
// would, without installing anything from the registry.
import { existsSync, lstatSync, mkdirSync, readFileSync, readdirSync, rmSync, symlinkSync } from "node:fs";
import { dirname, join, relative } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const { workspaces } = JSON.parse(readFileSync(join(root, "package.json"), "utf8"));

for (const pattern of workspaces) {
  const parent = join(root, pattern.replace(/\/\*$/, ""));
  for (const entry of readdirSync(parent)) {
    const dir = join(parent, entry);
    const manifest = join(dir, "package.json");
    if (!existsSync(manifest)) continue;
    const { name } = JSON.parse(readFileSync(manifest, "utf8"));
    const link = join(root, "node_modules", name);
    mkdirSync(dirname(link), { recursive: true });
    if (existsSync(link) || lstatSync(link, { throwIfNoEntry: false })) rmSync(link, { recursive: true, force: true });
    symlinkSync(relative(dirname(link), dir), link, "dir");
  }
}
