#!/usr/bin/env node
// Sync or verify shared Python helpers from scripts/shared/ into skills/<name>/scripts/.
// Keeps every skill folder 100% self-contained while maintaining a single canonical source.
//
// Usage:
//   node scripts/sync-shared.mjs --check
//   node scripts/sync-shared.mjs --sync <skill-name> <module.py>
//   node scripts/sync-shared.mjs --sync-all

import { copyFileSync, existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const SHARED_DIR = join(ROOT, "scripts", "shared");
const SKILLS_DIR = join(ROOT, "skills");

const args = process.argv.slice(2);
const mode = args[0] ?? "--check";

const sharedFiles = existsSync(SHARED_DIR)
  ? readdirSync(SHARED_DIR).filter((f) => f.endsWith(".py") && statSync(join(SHARED_DIR, f)).isFile())
  : [];

const skillNames = existsSync(SKILLS_DIR)
  ? readdirSync(SKILLS_DIR).filter((d) => statSync(join(SKILLS_DIR, d)).isDirectory()).sort()
  : [];

if (mode === "--check") {
  const problems = [];
  for (const mod of sharedFiles) {
    const canonical = readFileSync(join(SHARED_DIR, mod));
    for (const skill of skillNames) {
      const target = join(SKILLS_DIR, skill, "scripts", mod);
      if (existsSync(target) && !readFileSync(target).equals(canonical)) {
        problems.push(`${skill}: scripts/${mod} drifted from scripts/shared/${mod} (run: node scripts/sync-shared.mjs --sync-all)`);
      }
    }
  }
  for (const p of problems) console.log(`FAIL ${p}`);
  console.log(problems.length ? `${problems.length} shared-script drift problem(s)` : `OK: shared scripts in sync (${sharedFiles.length} canonical module(s))`);
  process.exit(problems.length ? 1 : 0);
}

if (mode === "--sync") {
  const skill = args[1];
  const mod = args[2];
  if (!skill || !mod) {
    console.error("Usage: node scripts/sync-shared.mjs --sync <skill-name> <module.py>");
    process.exit(2);
  }
  if (!skillNames.includes(skill)) {
    console.error(`Unknown skill: ${skill} (valid: ${skillNames.join(", ")})`);
    process.exit(2);
  }
  if (!sharedFiles.includes(mod)) {
    console.error(`Unknown shared helper: ${mod} (valid: ${sharedFiles.join(", ")})`);
    process.exit(2);
  }
  const src = join(SHARED_DIR, mod);
  const dst = join(SKILLS_DIR, skill, "scripts", mod);
  if (!existsSync(join(SKILLS_DIR, skill, "scripts"))) {
    console.error(`Target skill scripts/ directory not found: ${join(SKILLS_DIR, skill, "scripts")}`);
    process.exit(2);
  }
  copyFileSync(src, dst);
  console.log(`Synced scripts/shared/${mod} -> skills/${skill}/scripts/${mod}`);
  process.exit(0);
}

if (mode === "--sync-all") {
  let count = 0;
  for (const mod of sharedFiles) {
    const src = join(SHARED_DIR, mod);
    for (const skill of skillNames) {
      const dst = join(SKILLS_DIR, skill, "scripts", mod);
      if (existsSync(dst)) {
        copyFileSync(src, dst);
        console.log(`Synced scripts/shared/${mod} -> skills/${skill}/scripts/${mod}`);
        count++;
      }
    }
  }
  console.log(`Updated ${count} vendored copy/copies.`);
  process.exit(0);
}

console.error(`Unknown mode: ${mode}. Use --check, --sync <skill> <module.py>, or --sync-all.`);
process.exit(2);
