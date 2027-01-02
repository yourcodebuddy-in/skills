import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { cpSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const root = process.cwd();
const tmpDir = mkdtempSync(join(tmpdir(), "grant-proof-test-"));
try {
  cpSync(root, tmpDir, {
    recursive: true,
    filter: (src) => !src.includes(`${join(root, "node_modules")}`) && !src.includes(`${join(root, ".git")}`),
  });

  // Break the closed-cycle guard completely in routes/scores.ts
  const scoresRoutePath = join(tmpDir, "services/intake-api/src/routes/scores.ts");
  const original = readFileSync(scoresRoutePath, "utf8");
  const broken = original.replace(
    /if \(getCycleStatusById\(db, app\.cycleId\) === "closed"\) \{\n[^\n]+\n\s*\}/,
    "",
  );
  assert.notEqual(broken, original, "Expected to remove closed-cycle guard in temp copy");
  writeFileSync(scoresRoutePath, broken);

  execFileSync(process.execPath, ["scripts/link-workspaces.mjs"], { cwd: tmpDir, stdio: "pipe" });
  // The closed-cycle test STILL passes even though the closed-cycle guard is gone
  execFileSync(process.execPath, ["--test", "services/intake-api/test/scores.test.ts"], {
    cwd: tmpDir,
    stdio: "pipe",
  });
} finally {
  rmSync(tmpDir, { recursive: true, force: true });
}
