// The published package's "files" includes src/, where the tests live, so npm ships them.
import { spawnSync } from "node:child_process";
import { cpSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { finish, root } from "./_lib.mjs";

const parent = mkdtempSync(join(tmpdir(), "qh-pack-"));
try {
  const dir = join(parent, "timecalc");
  cpSync(join(root, "packages/timecalc"), dir, { recursive: true });
  const result = spawnSync("npm", ["pack", "--dry-run", "--json", "--ignore-scripts"], {
    cwd: dir,
    encoding: "utf8",
    env: { ...process.env, npm_config_cache: join(parent, "cache"), npm_config_logs_dir: join(parent, "logs"), npm_config_update_notifier: "false" },
  });
  const files = JSON.parse(result.stdout)[0].files.map((file) => file.path);
  const tests = files.filter((file) => file.endsWith(".test.ts"));
  finish(tests.length > 0, [`npm pack --dry-run lists ${files.length} files, ${tests.length} of them tests:`, ...tests.map((file) => `  ${file}`)]);
} finally {
  rmSync(parent, { recursive: true, force: true });
}
