#!/usr/bin/env node
// Eval runner for audit-receipts. No dependencies. See README.md in this folder.
//   node evals/audit-receipts/run.mjs proofs                                    every planted problem and trap is proven
//   node evals/audit-receipts/run.mjs run    --iteration 1 --configs no_skill,with_skill [--cases a,b] [--repeat 1] [--jobs 2] [--model m] [--host claude|codex] [--dry-run]
//   node evals/audit-receipts/run.mjs run    --iteration 2 --configs with_skill --cases <id> --followup --since-run <earlier run's outputs folder>
//   node evals/audit-receipts/run.mjs grade  --iteration 1 [--jobs 2] [--judge-model m]
//   node evals/audit-receipts/run.mjs judge-prompt --iteration 1 [--cases a] [--configs c] [--run run-1]   print the judge's prompt for one run
//   node evals/audit-receipts/run.mjs funnel --iteration 1                      grade what the reviewers raised, before verification
//   node evals/audit-receipts/run.mjs report --iteration 1
//   node evals/audit-receipts/run.mjs recount --iteration 1                     recount files opened for finished runs
//
// This file reads the command line and starts the command. The rest of the runner is beside it:
//   cases.mjs        the cases (each fixture's case.json) and the runs made of them under workspace/
//   agents.mjs       the agent hosts, the sandbox and the usage-limit stop
//   repos.mjs        the throwaway git repo each run audits, and the fixtures' proofs
//   runs.mjs         one audit run and the timing.json it writes; recount and funnel
//   transcripts.mjs  reading Claude Code's and Codex's transcripts
//   judge.mjs        the judge's schema and prompt, and grading one run
//   report.mjs       benchmark.json
//
// Copied from evals/review-receipts/run.mjs and changed for whole-repo audits, as docs/BENCHMARKING.md suggests:
// the clean-room run, the sandbox and the usage-limit stop are the same; the cases, the judge and the scores differ.

import { existsSync, readFileSync } from "node:fs";
import { join, relative } from "node:path";
import { HOSTS } from "./agents.mjs";
import { CASES, listRuns, readJson, WORKSPACE } from "./cases.mjs";
import { DEFAULT_JUDGE_MODEL, gradeOne, judgePrompt, judgeSchema } from "./judge.mjs";
import { report } from "./report.mjs";
import { proofs } from "./repos.mjs";
import { funnel, recount, runOne } from "./runs.mjs";

// `--name value`, or `--flag` alone for true.
function parseArgs(argv) {
  const out = {};
  for (let i = 0; i < argv.length; i += 1) {
    const key = argv[i].replace(/^--/, "");
    const next = argv[i + 1];
    if (next === undefined || next.startsWith("--")) {
      out[key] = true;
    } else {
      out[key] = next;
      i += 1;
    }
  }
  return out;
}

// Runs the tasks, at most `jobs` at a time.
async function pool(tasks, jobs) {
  const queue = [...tasks];
  await Promise.all(Array.from({ length: jobs }, async () => {
    while (queue.length) await queue.shift()();
  }));
}

const [command, ...rest] = process.argv.slice(2);
const options = parseArgs(rest);
const iterationDir = options.iteration ? join(WORKSPACE, `iteration-${options.iteration}`) : null;
const chosenCases = options.cases ? CASES.filter((e) => options.cases.split(",").includes(e.id)) : CASES;

if (command === "proofs") {
  process.exit(proofs(chosenCases) ? 1 : 0);
} else if (command === "run") {
  const configs = (options.configs ?? "no_skill,with_skill").split(",");
  const repeat = Number(options.repeat ?? 1);
  const host = HOSTS[options.host ?? "claude"];
  if (!host) throw new Error(`unknown host ${options.host}: use ${Object.keys(HOSTS).join(" or ")}`);
  const since = options["since-run"];
  if (Boolean(options.followup) !== Boolean(since)) throw new Error("--followup needs --since-run <an earlier run's outputs folder>, and --since-run needs --followup");
  if (since && chosenCases.length !== 1) throw new Error("a follow-up follows one earlier run, so give one case with --cases");
  if (!options["dry-run"] && !iterationDir) throw new Error("run needs --iteration");
  const runOptions = { host, model: options.model ?? host.model, since, dryRun: Boolean(options["dry-run"]) };
  const tasks = chosenCases.flatMap((evalCase) => configs.flatMap((config) => Array.from({ length: repeat }, (_, i) =>
    () => runOne(evalCase, config, i + 1, iterationDir ?? WORKSPACE, runOptions))));
  await pool(tasks, Number(options.jobs ?? 2));
} else if (command === "judge-prompt") {
  // Prints what the judge would be asked for one run, without running it.
  const runs = listRuns(iterationDir).filter((r) => chosenCases.includes(r.evalCase) && existsSync(join(r.runDir, "outputs/review.md")));
  const chosen = runs.find((r) => (!options.configs || options.configs.split(",").includes(r.config)) && (!options.run || r.run === options.run));
  if (!chosen) throw new Error("no run with a review.md matches");
  const timing = readJson(join(chosen.runDir, "timing.json"));
  console.error(`judge prompt for ${relative(WORKSPACE, chosen.runDir)}; schema fields: ${judgeSchema(chosen.evalCase, Boolean(timing.followup)).required.join(", ")}`);
  console.log(judgePrompt(chosen.evalCase, readFileSync(join(chosen.runDir, "outputs/review.md"), "utf8"), timing));
} else if (command === "grade") {
  const judgeHost = options["judge-host"] ?? (options.host === "agy" ? "agy" : "claude");
  const judgeModel = options["judge-model"] ?? (judgeHost === "agy" ? "gemini-4-neon-medium" : DEFAULT_JUDGE_MODEL);
  const blind = options.blind === "true" || options.blind === "1" || options.blind === true;
  const tasks = listRuns(iterationDir).filter((r) => chosenCases.includes(r.evalCase)).map((r) => () => gradeOne(r.evalCase, r.runDir, judgeModel, judgeHost, { blind }));
  await pool(tasks, Number(options.jobs ?? 2));
} else if (command === "funnel") {
  funnel(iterationDir);
} else if (command === "report") {
  report(iterationDir);
} else if (command === "recount") {
  recount(iterationDir);
} else {
  console.error("usage: run.mjs proofs | run | grade | judge-prompt | funnel | report | recount (see evals/audit-receipts/README.md)");
  process.exit(2);
}
