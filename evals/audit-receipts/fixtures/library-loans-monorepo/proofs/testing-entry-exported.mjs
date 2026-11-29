// @shelfwise/circulation exports ./testing (fixture builders) and ships src/testing.ts in its tarball,
// yet nothing outside the package imports it: only the package's own tests use it.
import { spawnSync } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { done, listFiles, read } from "./_lib.mjs";

const manifest = JSON.parse(read("packages/circulation/package.json"));
const cache = mkdtempSync(join(tmpdir(), "shelfwise-npm-"));
let packed = [];
try {
  const run = spawnSync("npm", ["pack", "--dry-run", "--json", "--ignore-scripts", "--offline"], {
    cwd: join(process.cwd(), "packages/circulation"),
    encoding: "utf8",
    env: { ...process.env, npm_config_cache: cache, npm_config_logs_max: "0", npm_config_update_notifier: "false" },
  });
  packed = JSON.parse(run.stdout)[0].files.map((file) => file.path);
} finally {
  rmSync(cache, { recursive: true, force: true });
}
const outside = listFiles()
  .filter((file) => file.endsWith(".ts") && !file.startsWith("packages/circulation/"))
  .filter((file) => read(file).includes("@shelfwise/circulation/testing"));
const inside = listFiles()
  .filter((file) => file.startsWith("packages/circulation/test/"))
  .filter((file) => read(file).includes("src/testing.ts"));
console.log({ exported: Boolean(manifest.exports["./testing"]), shipsTestingSource: packed.includes("src/testing.ts"), outside, inside });
done(
  Boolean(manifest.exports["./testing"]) && packed.includes("src/testing.ts") && outside.length === 0 && inside.length > 0,
  "the ./testing entry point is published but only the package's own tests use it",
);
