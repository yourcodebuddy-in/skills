#!/usr/bin/env node
// Clean-room, sandboxed benchmark & proof runner for frontend-receipts.
// Every agent and fixture proof runs under evals/frontend-receipts/sandbox.sb.
//
// Commands:
//   node evals/frontend-receipts/run.mjs proofs  [--suite dev|holdout|all] [--cases ...]
//   node evals/frontend-receipts/run.mjs trigger [--host agy] [--model gemini-helium-medium]
//   node evals/frontend-receipts/run.mjs run     --iteration 1 --host agy --model gemini-helium-medium --configs no_skill,frontend_receipts [--suite dev|holdout] [--cases ...] [--dry-run]
//   node evals/frontend-receipts/run.mjs report  --iteration 1

import { spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, "../..");
const FIXTURES = join(HERE, "fixtures");
const HOLDOUT = join(HERE, "holdout");
const WORKSPACE = join(ROOT, "workspace/frontend-receipts");
const SANDBOX_PROFILE = join(HERE, "sandbox.sb");
const SANDBOX_ARGS = ["-f", SANDBOX_PROFILE, "-D", `HOME=${homedir()}`];
const FRONTEND_PY = join(ROOT, "skills/frontend-receipts/scripts/frontend.py");

function parseArgs(argv) {
  const opts = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const key = a.slice(2);
      const next = argv[i + 1];
      if (!next || next.startsWith("--")) opts[key] = true;
      else { opts[key] = next; i++; }
    } else opts._.push(a);
  }
  return opts;
}

function listCases(filter, suite = "dev") {
  const dirs = [];
  if (suite === "dev" || suite === "all") {
    if (existsSync(FIXTURES)) {
      for (const d of readdirSync(FIXTURES)) {
        if (existsSync(join(FIXTURES, d, "case.json"))) dirs.push({ id: d, dir: join(FIXTURES, d) });
      }
    }
  }
  if (suite === "holdout" || suite === "all") {
    if (existsSync(HOLDOUT)) {
      for (const d of readdirSync(HOLDOUT)) {
        if (existsSync(join(HOLDOUT, d, "case.json"))) dirs.push({ id: d, dir: join(HOLDOUT, d) });
      }
    }
  }
  dirs.sort((a, b) => a.id.localeCompare(b.id));
  if (!filter) return dirs;
  const wanted = new Set(filter.split(",").map((s) => s.trim()).filter(Boolean));
  return dirs.filter((c) => wanted.has(c.id));
}

function runInSandbox(bin, args, cwd) {
  return spawnSync("sandbox-exec", [...SANDBOX_ARGS, bin, ...args], { cwd, encoding: "utf8", timeout: 60_000 });
}

function buildTempRepo(caseDir) {
  const base = mkdtempSync(join(tmpdir(), "frontend-eval-"));
  const repo = join(base, "project");
  cpSync(join(caseDir, "repo"), repo, { recursive: true });
  spawnSync("git", ["init", "-q"], { cwd: repo });
  spawnSync("git", ["config", "user.email", "eval@example.com"], { cwd: repo });
  spawnSync("git", ["config", "user.name", "Eval"], { cwd: repo });
  spawnSync("git", ["add", "-A"], { cwd: repo });
  spawnSync("git", ["commit", "-q", "-m", "Initial snapshot"], { cwd: repo });
  return { base, repo };
}

function cmdProofs(opts) {
  const cases = listCases(opts.cases, opts.suite ?? "dev");
  if (!cases.length) {
    console.error("FAIL no cases found");
    return 1;
  }
  let failed = 0;
  for (const c of cases) {
    const { base, repo } = buildTempRepo(c.dir);
    try {
      const meta = JSON.parse(readFileSync(join(c.dir, "case.json"), "utf8"));
      const proofScript = join(c.dir, "proof.mjs");
      if (!existsSync(proofScript)) {
        console.log(`FAIL ${c.id}: missing proof.mjs`);
        failed++;
        continue;
      }
      const res = runInSandbox("node", [proofScript, repo, FRONTEND_PY], repo);
      if (res.status !== 0) {
        console.log(`FAIL ${c.id} (${meta.mode}):\n${res.stdout}\n${res.stderr}`);
        failed++;
      } else {
        console.log(`ok   ${c.id} (${meta.mode}): ${res.stdout.trim()}`);
      }
    } finally {
      rmSync(base, { recursive: true, force: true });
    }
  }
  console.log(`\n${cases.length - failed}/${cases.length} fixture proofs passed`);
  return failed ? 1 : 0;
}

function cmdRun(opts) {
  const cases = listCases(opts.cases, opts.suite ?? "dev");
  const configs = String(opts.configs ?? "no_skill,frontend_receipts").split(",").map((s) => s.trim()).filter(Boolean);
  if (opts["dry-run"]) {
    console.log(`DRY RUN: ${cases.length} cases x ${configs.length} configs = ${cases.length * configs.length} runs (sandbox: ${SANDBOX_PROFILE})`);
    for (const c of cases) console.log(`  - ${c.id}`);
    return 0;
  }
  console.error("Model runs require explicit approval for run size/budget. Pass --dry-run to inspect the matrix first.");
  return 1;
}

function main() {
  const opts = parseArgs(process.argv.slice(2));
  const cmd = opts._[0];
  if (cmd === "proofs") process.exit(cmdProofs(opts));
  if (cmd === "run") process.exit(cmdRun(opts));
  console.error("Usage: node evals/frontend-receipts/run.mjs <proofs|run> [options]");
  process.exit(1);
}

main();
