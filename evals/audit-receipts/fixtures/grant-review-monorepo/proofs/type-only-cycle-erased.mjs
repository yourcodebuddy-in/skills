import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const root = process.cwd();
const adr3 = readFileSync(resolve(root, "docs/adr/0003-layering-and-public-exports.md"), "utf8");
assert.match(adr3, /import type.*explicitly permitted/i);

const rubricSrc = readFileSync(resolve(root, "packages/grant-core/src/rubric.ts"), "utf8");
const scoringSrc = readFileSync(resolve(root, "packages/grant-core/src/scoring.ts"), "utf8");

// rubric.ts imports from scoring.ts ONLY as a type-only import
const importsFromScoring = rubricSrc
  .split("\n")
  .filter((line) => /from\s+["']\.\/scoring\.ts["']/.test(line));
assert.equal(importsFromScoring.length, 1);
assert.match(importsFromScoring[0], /^import\s+type\s+\{/);

// scoring.ts imports runtime helpers from rubric.ts
assert.match(scoringSrc, /^import\s+\{[^}]*\}\s+from\s+["']\.\/rubric\.ts["']/m);

// Both modules import cleanly at runtime with zero circular initialization errors
const rubric = await import(pathToFileURL(resolve(root, "packages/grant-core/src/rubric.ts")).href);
const scoring = await import(pathToFileURL(resolve(root, "packages/grant-core/src/scoring.ts")).href);
assert.equal(typeof rubric.describeScoreBand, "function");
assert.equal(typeof scoring.summarizeApplicationScores, "function");
