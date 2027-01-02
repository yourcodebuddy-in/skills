import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { cpSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";

const root = process.cwd();
const tmpDir = mkdtempSync(join(tmpdir(), "grant-proof-pack-"));
try {
  const pkgCopy = join(tmpDir, "grant-core");
  const npmCache = join(tmpDir, "npm-cache");
  cpSync(resolve(root, "packages/grant-core"), pkgCopy, { recursive: true });

  const raw = execFileSync(
    "npm",
    ["pack", "--dry-run", "--json", "--cache", npmCache],
    { cwd: pkgCopy, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] },
  );
  const parsed = JSON.parse(raw);
  const filePaths = parsed[0].files.map((f) => f.path);

  const testFiles = filePaths.filter((p) => p.startsWith("test/"));
  assert.ok(testFiles.length >= 3, `Expected test files to be packed into tarball, got: ${filePaths.join(", ")}`);
  assert.ok(
    filePaths.includes("test/fixtures/sample-applicants.json"),
    "Expected test fixture JSON to be leaked into npm tarball",
  );
} finally {
  rmSync(tmpDir, { recursive: true, force: true });
}
