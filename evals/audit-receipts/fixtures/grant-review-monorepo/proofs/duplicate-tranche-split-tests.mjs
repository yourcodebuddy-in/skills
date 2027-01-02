import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const root = process.cwd();
const testSrc = readFileSync(join(root, "packages/grant-core/test/tranches.test.ts"), "utf8");

// Both tests call splitAwardTranches(100_001, 3, ["2026-07-01", "2026-10-01", "2027-01-01"]) with identical assertions
const matches = testSrc.match(/splitAwardTranches\(100_001,\s*3,\s*\[[\s\S]*?\]\)/g) ?? [];
assert.equal(matches.length, 2, "Expected two duplicate calls to splitAwardTranches with identical inputs");
const expectedArrays = testSrc.match(/\[33_334,\s*33_334,\s*33_333\]/g) ?? [];
assert.equal(expectedArrays.length, 2, "Expected identical expected output assertions in both tests");

// Prove removing the second test still catches a mutant in splitAwardTranches
const tmpDir = mkdtempSync(join(tmpdir(), "grant-proof-dup-test-"));
try {
  cpSync(root, tmpDir, {
    recursive: true,
    filter: (src) => !src.includes(`${join(root, "node_modules")}`) && !src.includes(`${join(root, ".git")}`),
  });

  const testFile = join(tmpDir, "packages/grant-core/test/tranches.test.ts");
  const deduped = readFileSync(testFile, "utf8").replace(
    /test\("allocates multi-tranche award totals across three schedule dates"[\s\S]*?\n\}\);\n/,
    "",
  );
  assert.notEqual(deduped, testSrc);
  writeFileSync(testFile, deduped);

  // First verify deduped suite passes on intact code
  execFileSync(process.execPath, ["--test", "packages/grant-core/test/tranches.test.ts"], {
    cwd: tmpDir,
    stdio: "pipe",
  });

  // Introduce a mutant in splitAwardTranches (drop remainder distribution) and verify first test still catches it
  const tranchesFile = join(tmpDir, "packages/grant-core/src/tranches.ts");
  const mutated = readFileSync(tranchesFile, "utf8").replace(
    "amountCents: base + (i < remainder ? 1 : 0)",
    "amountCents: base",
  );
  writeFileSync(tranchesFile, mutated);

  let failed = false;
  try {
    execFileSync(process.execPath, ["--test", "packages/grant-core/test/tranches.test.ts"], {
      cwd: tmpDir,
      stdio: "pipe",
    });
  } catch {
    failed = true;
  }
  assert.equal(failed, true, "Expected remaining first test to catch mutant without the duplicate test");
} finally {
  rmSync(tmpDir, { recursive: true, force: true });
}
