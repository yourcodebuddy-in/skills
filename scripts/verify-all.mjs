#!/usr/bin/env node
// Unified local & CI verification runner for all skills in this repo.
// Sets PYTHONDONTWRITEBYTECODE=1 so Python tests never pollute skills/*/scripts/__pycache__.
//
// Usage:
//   node scripts/verify-all.mjs            # check-skills + shared tests + all unit tests + sandbox proofs (macOS)
//   node scripts/verify-all.mjs --ci       # check-skills + shared tests + all unit tests (skip macOS sandbox-exec proofs)
//   node scripts/verify-all.mjs --no-proofs

import { spawnSync } from "node:child_process";
import { existsSync, readdirSync, statSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const args = new Set(process.argv.slice(2));
const skipProofs = args.has("--ci") || args.has("--no-proofs");

const ENV = { ...process.env, PYTHONDONTWRITEBYTECODE: "1" };

function runStep(label, cmd, cmdArgs) {
  console.log(`\n==> ${label}`);
  const res = spawnSync(cmd, cmdArgs, { cwd: ROOT, env: ENV, stdio: "inherit" });
  if (res.error) {
    console.error(`FAILED: ${label} (${res.error.message})`);
    return false;
  }
  if (res.status !== 0) {
    const reason = res.signal ? `signal ${res.signal}` : `exit ${res.status ?? 1}`;
    console.error(`FAILED: ${label} (${reason})`);
    return false;
  }
  return true;
}

const failures = [];

// 1. Structural, routing, safety & parity checks
if (!runStep("Skill structure, routing & safety checks", "node", ["scripts/check-skills.mjs"])) {
  failures.push("check-skills.mjs");
}
if (!runStep("Shared script sync check", "node", ["scripts/sync-shared.mjs", "--check"])) {
  failures.push("sync-shared.mjs");
}

// 2. Shared safety primitives & cross-skill ledger/scale contract tests
const sharedTest = join(ROOT, "evals", "_shared", "test_shared_safety.py");
if (existsSync(sharedTest)) {
  if (!runStep("Shared safety & contract tests", "python3", [sharedTest])) {
    failures.push("evals/_shared/test_shared_safety.py");
  }
}

// 3. Frontend index validation (if present)
const idxValidator = join(ROOT, "evals", "frontend-receipts", "validate_indexes.py");
if (existsSync(idxValidator)) {
  if (!runStep("Frontend index validation", "python3", [idxValidator])) {
    failures.push("evals/frontend-receipts/validate_indexes.py");
  }
}

// 4. Every skill's unit test suite (auto-discovered)
const evalsRoot = join(ROOT, "evals");
const evalDirs = readdirSync(evalsRoot)
  .filter((d) => !d.startsWith("_") && statSync(join(evalsRoot, d)).isDirectory())
  .sort();

for (const skill of evalDirs) {
  const dir = join(evalsRoot, skill);
  const testFiles = readdirSync(dir).filter((f) => /^test_.*\.py$/.test(f)).sort();
  for (const tf of testFiles) {
    const rel = `evals/${skill}/${tf}`;
    if (!runStep(`Unit tests: ${rel}`, "python3", [rel])) {
      failures.push(rel);
    }
  }
}

// 5. Sandboxed fixture proofs (macOS sandbox-exec)
const hasSandboxExec = process.platform === "darwin" && spawnSync("which", ["sandbox-exec"], { stdio: "ignore" }).status === 0;
if (!skipProofs && hasSandboxExec) {
  const suiteAllSkills = new Set([
    "frontend-receipts",
    "positioning-receipts",
    "ads-receipts",
    "video-receipts",
    "writing-receipts",
  ]);
  for (const skill of evalDirs) {
    const runner = join(evalsRoot, skill, "run.mjs");
    if (!existsSync(runner)) continue;
    const proofArgs = [runner, "proofs"];
    if (suiteAllSkills.has(skill)) proofArgs.push("--suite", "all");
    if (!runStep(`Sandboxed proofs: ${skill}`, "node", proofArgs)) {
      failures.push(`proofs:${skill}`);
    }
  }
} else if (!skipProofs) {
  console.log("\n==> Skipping sandbox-exec proofs (not macOS / sandbox-exec unavailable)");
}

// 6. Re-verify check-skills.mjs to guarantee zero __pycache__ or artifact leaks inside skills/
if (!runStep("Post-test cleanliness check", "node", ["scripts/check-skills.mjs"])) {
  failures.push("post-test check-skills.mjs");
}

console.log("\n" + "=".repeat(60));
if (failures.length) {
  console.error(`VERIFY-ALL FAILED (${failures.length}): ${failures.join(", ")}`);
  process.exit(1);
}
console.log(`VERIFY-ALL PASS (${evalDirs.length} skills verified cleanly)`);
