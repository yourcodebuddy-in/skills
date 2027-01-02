import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join, relative, resolve } from "node:path";

const root = process.cwd();
const lock = JSON.parse(readFileSync(resolve(root, "package-lock.json"), "utf8"));
const apiPkg = JSON.parse(readFileSync(resolve(root, "services/intake-api/package.json"), "utf8"));
assert.ok(apiPkg.dependencies.got, "Expected services/intake-api to declare got dependency");

// Walk got's transitive dependency tree in package-lock.json
const visited = new Set();
const queue = ["got"];
while (queue.length > 0) {
  const name = queue.shift();
  if (visited.has(name)) continue;
  const entry = lock.packages[`node_modules/${name}`];
  if (!entry) continue;
  visited.add(name);
  for (const dep of Object.keys(entry.dependencies ?? {})) {
    if (!visited.has(dep)) queue.push(dep);
  }
}
assert.ok(visited.size >= 15, `Expected got to pull a large dependency tree (>=15 packages), got ${visited.size}`);

// Verify only one import and one call site exist across the entire repo
function walkTs(dir, out = []) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === "node_modules" || entry.name === ".git") continue;
    const full = join(dir, entry.name);
    if (entry.isDirectory()) walkTs(full, out);
    else if (/\.(ts|js|mjs)$/.test(entry.name)) out.push(full);
  }
  return out;
}

const imports = [];
let callCount = 0;
for (const file of walkTs(root)) {
  const content = readFileSync(file, "utf8");
  if (/from\s+["']got["']/.test(content)) {
    imports.push(relative(root, file).replaceAll("\\", "/"));
    const matches = content.match(/\bgot\.(post|get|put|patch|delete)\s*\(/g) ?? [];
    callCount += matches.length;
  }
}

assert.deepEqual(imports, ["services/intake-api/src/notify/webhook-sender.ts"]);
assert.equal(callCount, 1, "Expected got to be used for a single HTTP call");
