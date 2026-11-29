// Where the runner's files live: the cases it knows, from each fixture's case.json, and the runs it has
// made of them under workspace/audit-receipts/iteration-N/.

import { existsSync, readdirSync, readFileSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

export const HERE = dirname(fileURLToPath(import.meta.url));
export const ROOT = resolve(HERE, "../..");
export const WORKSPACE = join(ROOT, "workspace/audit-receipts");

export const readJson = (path) => JSON.parse(readFileSync(path, "utf8"));

// Each fixture's case.json is its answer key, so there's one source of truth per case.
export const CASES = readdirSync(join(HERE, "fixtures"))
  .filter((id) => existsSync(join(HERE, "fixtures", id, "case.json")))
  .map((id) => readJson(join(HERE, "fixtures", id, "case.json")));

// Every run in an iteration, laid out as eval-<case id>/<config>/run-<n>, in the order of CASES.
export function listRuns(iterationDir) {
  const runs = [];
  for (const evalCase of CASES) {
    const evalDir = join(iterationDir, `eval-${evalCase.id}`);
    if (!existsSync(evalDir)) continue;
    for (const config of readdirSync(evalDir)) {
      for (const run of readdirSync(join(evalDir, config))) runs.push({ evalCase, config, run, runDir: join(evalDir, config, run) });
    }
  }
  return runs;
}
