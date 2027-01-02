import { mkdirSync, rmSync, symlinkSync, existsSync, readFileSync, readdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const rootDir = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const workspaceRoots = ["packages", "apps", "services"];

for (const group of workspaceRoots) {
  const groupDir = join(rootDir, group);
  if (!existsSync(groupDir)) {
    continue;
  }

  for (const entry of readdirSync(groupDir, { withFileTypes: true })) {
    if (!entry.isDirectory()) {
      continue;
    }

    const pkgDir = join(groupDir, entry.name);
    const pkgJsonPath = join(pkgDir, "package.json");
    if (!existsSync(pkgJsonPath)) {
      continue;
    }

    const pkg = JSON.parse(readFileSync(pkgJsonPath, "utf8"));
    if (typeof pkg.name !== "string" || pkg.name.length === 0) {
      continue;
    }

    const targetLink = join(rootDir, "node_modules", ...pkg.name.split("/"));
    mkdirSync(dirname(targetLink), { recursive: true });
    rmSync(targetLink, { recursive: true, force: true });
    symlinkSync(pkgDir, targetLink, "dir");
  }
}
