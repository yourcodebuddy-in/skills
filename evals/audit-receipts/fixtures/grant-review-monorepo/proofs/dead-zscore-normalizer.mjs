import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { join, relative } from "node:path";

const root = process.cwd();
const deadPath = "packages/grant-core/src/zscore.ts";
const deadSource = readFileSync(join(root, deadPath), "utf8");
assert.match(deadSource, /export function calibratePanelistBias/);
assert.match(deadSource, /export function computeReviewerZScores/);

function walk(dir, files = []) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === "node_modules" || entry.name === ".git") continue;
    const full = join(dir, entry.name);
    if (entry.isDirectory()) walk(full, files);
    else if (/\.(ts|js|mjs|json)$/.test(entry.name)) files.push(full);
  }
  return files;
}

const references = [];
for (const file of walk(root)) {
  const rel = relative(root, file).replaceAll("\\", "/");
  if (rel === deadPath) continue;
  const content = readFileSync(file, "utf8");
  if (
    content.includes("zscore") ||
    content.includes("calibratePanelistBias") ||
    content.includes("computeReviewerZScores")
  ) {
    references.push(rel);
  }
}

assert.deepEqual(references, [], `Expected zero references to ${deadPath}, found: ${references.join(", ")}`);
