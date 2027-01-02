import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";

const root = process.cwd();
const archDoc = readFileSync(resolve(root, "docs/ARCHITECTURE.md"), "utf8");
const adr3 = readFileSync(resolve(root, "docs/adr/0003-layering-and-public-exports.md"), "utf8");
assert.match(archDoc, /Route handlers must call `src\/store\/` repositories and never import `node:sqlite`/);
assert.match(adr3, /Route modules must never import `node:sqlite` or execute SQL queries directly/);

const cyclesRoute = readFileSync(resolve(root, "services/intake-api/src/routes/cycles.ts"), "utf8");
assert.match(cyclesRoute, /import\s+\{\s*DatabaseSync\s*\}\s+from\s+["']node:sqlite["']/);
assert.match(cyclesRoute, /db\s*\.\s*prepare\(/);
