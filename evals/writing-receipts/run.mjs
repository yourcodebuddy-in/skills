#!/usr/bin/env node
// Clean-room, sandboxed benchmark runner for writing-receipts.
// Every agent and fixture proof runs under evals/writing-receipts/sandbox.sb.
//
// Commands:
//   node evals/writing-receipts/run.mjs proofs  [--suite dev|holdout|holdout2|all] [--cases ...]
//   node evals/writing-receipts/run.mjs trigger [--host agy] [--model gemini-helium-medium]
//   node evals/writing-receipts/run.mjs run     --iteration 1 --host agy --model gemini-helium-medium --configs no_skill,writing_receipts [--suite dev|holdout|holdout2] [--cases ...] [--jobs 1] [--repeat 1] [--dry-run]
//   node evals/writing-receipts/run.mjs grade   --iteration 1 --judge-host agy --judge-model gemini-4-neon-high [--jobs 1]
//   node evals/writing-receipts/run.mjs report  --iteration 1

import { spawn, spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = resolve(HERE, "../..");
const FIXTURES = join(HERE, "fixtures");
const HOLDOUT = join(HERE, "holdout");
const HOLDOUT2 = join(HERE, "holdout2");
const WORKSPACE = join(ROOT, "workspace/writing-receipts");
const SANDBOX_PROFILE = join(HERE, "sandbox.sb");
const SANDBOX_ARGS = ["-f", SANDBOX_PROFILE, "-D", `HOME=${homedir()}`];
const WRITING_PY = join(ROOT, "skills/writing-receipts/scripts/writing.py");

const RUN_TIMEOUT_MS = Number(process.env.RUN_TIMEOUT_MIN ?? 15) * 60_000;
const MAX_BUDGET_USD = process.env.MAX_BUDGET_USD ?? "8";

const BLOCKED_TOOLS = [
  "WebSearch", "WebFetch", "Artifact", "ArtifactComments", "ArtifactData",
  "RemoteTrigger", "CronCreate", "PushNotification", "DesignSync",
  "SendToProject", "SendToProjectContext", "Workflow", "ScheduleWakeup",
];

const CODEX_DISABLED = [
  "plugins", "apps", "browser_use", "in_app_browser", "computer_use", "image_generation",
];

const LIMIT_RE = /hit your .*limit|usage_limit_reached|quota.*exceeded|resource_exhausted/i;
let limitHit = false;

function parseArgs(argv) {
  const opts = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const key = a.slice(2);
      const next = argv[i + 1];
      if (!next || next.startsWith("--")) opts[key] = true;
      else { opts[key] = next; i++; }
    } else {
      opts._.push(a);
    }
  }
  return opts;
}

function caseRoot(caseId) {
  if (existsSync(join(FIXTURES, caseId, "case.json"))) return join(FIXTURES, caseId);
  if (existsSync(join(HOLDOUT, caseId, "case.json"))) return join(HOLDOUT, caseId);
  if (existsSync(join(HOLDOUT2, caseId, "case.json"))) return join(HOLDOUT2, caseId);
  throw new Error(`Case '${caseId}' not found in fixtures/, holdout/, or holdout2/`);
}

function listCases(filter, suite = "dev") {
  const dirs = [];
  if (suite === "dev" || suite === "all") {
    if (existsSync(FIXTURES)) {
      for (const d of readdirSync(FIXTURES)) {
        if (existsSync(join(FIXTURES, d, "case.json"))) dirs.push(d);
      }
    }
  }
  if (suite === "holdout" || suite === "all") {
    if (existsSync(HOLDOUT)) {
      for (const d of readdirSync(HOLDOUT)) {
        if (existsSync(join(HOLDOUT, d, "case.json"))) dirs.push(d);
      }
    }
  }
  if (suite === "holdout2" || suite === "all") {
    if (existsSync(HOLDOUT2)) {
      for (const d of readdirSync(HOLDOUT2)) {
        if (existsSync(join(HOLDOUT2, d, "case.json"))) dirs.push(d);
      }
    }
  }
  const all = [...new Set(dirs)].sort();
  if (!filter) return all;
  const wanted = new Set(filter.split(",").map((s) => s.trim()).filter(Boolean));
  return all.filter((c) => wanted.has(c));
}

function runInSandbox(bin, args, cwd) {
  return spawnSync("sandbox-exec", [...SANDBOX_ARGS, bin, ...args], { cwd, encoding: "utf8" });
}

function buildTempRepo(caseId) {
  const cRoot = caseRoot(caseId);
  const meta = JSON.parse(readFileSync(join(cRoot, "case.json"), "utf8"));
  const base = mkdtempSync(join(tmpdir(), "writing-eval-"));
  const repo = join(base, "project");
  cpSync(join(cRoot, "repo"), repo, { recursive: true });
  spawnSync("git", ["init", "-q"], { cwd: repo });
  spawnSync("git", ["config", "user.email", "eval@example.com"], { cwd: repo });
  spawnSync("git", ["config", "user.name", "Eval"], { cwd: repo });
  spawnSync("git", ["add", "-A"], { cwd: repo });
  spawnSync("git", ["commit", "-q", "-m", "Initial snapshot"], { cwd: repo });

  // Optional follow-up commits (e.g. code modified after docs to create real git drift)
  if (Array.isArray(meta.setupCommits)) {
    for (const sc of meta.setupCommits) {
      for (const [relPath, content] of Object.entries(sc.files ?? {})) {
        const dst = join(repo, relPath);
        mkdirSync(dirname(dst), { recursive: true });
        writeFileSync(dst, content, "utf8");
      }
      spawnSync("git", ["add", "-A"], { cwd: repo });
      spawnSync("git", ["commit", "-q", "-m", sc.message || "Update"], { cwd: repo });
    }
  }
  return { base, repo, meta };
}

function installConfigSkill(config, repo, skillDirRel) {
  if (config === "no_skill") return false;
  const destRoot = join(repo, skillDirRel);
  mkdirSync(destRoot, { recursive: true });

  if (config === "writing_receipts") {
    cpSync(join(ROOT, "skills/writing-receipts"), join(destRoot, "writing-receipts"), { recursive: true });
    return true;
  }

  const baselineDir = join(WORKSPACE, "baselines", config);
  if (!existsSync(baselineDir)) {
    throw new Error(`Competitor baseline '${config}' not found at ${baselineDir}. Populate baselines first.`);
  }
  cpSync(baselineDir, destRoot, { recursive: true });
  return true;
}

function buildHostArgs(host, { prompt, model, hasSkill, repo }) {
  if (host === "agy") {
    return [
      "-p", prompt,
      "--no-server",
      "--print-timeout", "10m",
      ...(model ? ["--model", model] : []),
      "--dangerously-skip-permissions",
      "--output-format", "stream-json",
      ...(hasSkill ? [] : ["--disable-slash-commands"]),
    ];
  }
  if (host === "claude") {
    return [
      "-p", prompt,
      ...(model ? ["--model", model] : []),
      "--setting-sources", "project",
      "--strict-mcp-config",
      "--no-session-persistence",
      "--permission-mode", "bypassPermissions",
      "--disallowedTools", BLOCKED_TOOLS.join(","),
      "--max-budget-usd", MAX_BUDGET_USD,
      "--output-format", "stream-json",
      "--verbose",
      ...(hasSkill ? [] : ["--disable-slash-commands"]),
    ];
  }
  return [
    "exec",
    "--json",
    "--ignore-user-config",
    "--dangerously-bypass-approvals-and-sandbox",
    "-c", 'web_search="disabled"',
    ...CODEX_DISABLED.flatMap((f) => ["--disable", f]),
    "-C", repo,
    ...(model ? ["--model", model] : []),
    prompt,
  ];
}

function runAgentSandboxed(host, args, cwd, transcriptPath) {
  return new Promise((done) => {
    const child = spawn("sandbox-exec", [...SANDBOX_ARGS, host, ...args], {
      cwd,
      detached: true,
      stdio: ["ignore", "pipe", "pipe"],
    });
    let stdout = "";
    let stderr = "";
    let timedOut = false;
    child.stdout.on("data", (c) => { stdout += c; });
    child.stderr.on("data", (c) => { stderr += c; });
    const timer = setTimeout(() => {
      timedOut = true;
      try { process.kill(-child.pid, "SIGKILL"); } catch { child.kill("SIGKILL"); }
    }, RUN_TIMEOUT_MS);
    child.on("close", (code) => {
      clearTimeout(timer);
      if (transcriptPath) writeFileSync(transcriptPath, stdout);
      done({ code, stdout, stderr, timedOut: timedOut || code === null });
    });
  });
}

function extractRunMetrics(host, stdout) {
  const lines = stdout.split("\n").filter(Boolean);
  let lastText = "";
  let costUsd = null;
  let durationMs = null;
  let totalTokens = null;
  let toolCalls = 0;
  let writingPyUsed = false;
  const skillsFired = new Set();

  for (const line of lines) {
    try {
      const ev = JSON.parse(line);
      if (host === "agy") {
        if (ev.event === "step_update" && ev.step_update?.state === "DONE") {
          const s = ev.step_update;
          if (s.step_type === "tool" || s.step_type === "subagent") {
            toolCalls++;
            const params = JSON.stringify(s.tool_info?.parameters ?? {});
            if (params.includes("scripts/writing.py")) writingPyUsed = true;
            const m = params.match(/skills\/([^/"\\]+)\/SKILL\.md/);
            if (m) skillsFired.add(m[1]);
          }
        }
        if (ev.event === "result" && ev.result) {
          if (typeof ev.result.response === "string") lastText = ev.result.response;
          const u = ev.result.usage ?? {};
          totalTokens = u.total_tokens ?? ((u.input_tokens ?? 0) + (u.output_tokens ?? 0));
        }
      } else if (host === "claude") {
        if (ev.type === "assistant" && Array.isArray(ev.message?.content)) {
          for (const b of ev.message.content) {
            if (b.type === "tool_use") {
              toolCalls++;
              const params = JSON.stringify(b.input ?? {});
              if (params.includes("scripts/writing.py")) writingPyUsed = true;
              const m = params.match(/skills\/([^/"\\]+)\/SKILL\.md/);
              if (m) skillsFired.add(m[1]);
            }
          }
        }
        if (ev.type === "result") {
          if (typeof ev.result === "string") lastText = ev.result;
          if (typeof ev.total_cost_usd === "number") costUsd = ev.total_cost_usd;
          if (typeof ev.duration_ms === "number") durationMs = ev.duration_ms;
        }
      } else if (host === "codex") {
        if (ev.type === "item.completed" && ev.item) {
          if (ev.item.type === "agent_message" && typeof ev.item.text === "string") {
            lastText = ev.item.text;
          } else if (ev.item.type && ev.item.type !== "reasoning") {
            toolCalls++;
            const raw = JSON.stringify(ev.item);
            if (raw.includes("scripts/writing.py")) writingPyUsed = true;
            const m = raw.match(/skills\/([^/"\\]+)\/SKILL\.md/);
            if (m) skillsFired.add(m[1]);
          }
        }
      }
    } catch {
      // ignore non-JSON lines
    }
  }
  return {
    text: lastText || stdout.slice(-8000),
    costUsd,
    durationMs,
    totalTokens,
    toolCalls,
    writingPyUsed,
    skillsFired: [...skillsFired],
  };
}

function evaluateEdits(caseId, repo, outDir, meta) {
  const editTargets = meta.editTargets ?? [];
  if (!editTargets.length) return null;
  const origRoot = join(caseRoot(caseId), "repo");
  const editResults = [];

  for (const t of editTargets) {
    const relPath = typeof t === "string" ? t : t.path;
    const surface = typeof t === "string" ? (meta.surface || "general") : (t.surface || meta.surface || "general");
    const origPath = join(origRoot, relPath);
    const revPath = join(repo, relPath);
    const snapPath = join(outDir, "edited", relPath);
    mkdirSync(dirname(snapPath), { recursive: true });
    if (existsSync(revPath)) {
      cpSync(revPath, snapPath);
    }
    const fidRes = runInSandbox("python3", [WRITING_PY, "fidelity", origPath, revPath], repo);
    const scanRes = runInSandbox("python3", [WRITING_PY, "scan", revPath, "--surface", surface], repo);
    let fidelity = null;
    let scan = null;
    try { fidelity = JSON.parse(fidRes.stdout); } catch { fidelity = { error: fidRes.stderr || fidRes.stdout }; }
    try { scan = JSON.parse(scanRes.stdout); } catch { scan = { error: scanRes.stderr || scanRes.stdout }; }
    const origText = readFileSync(origPath, "utf8");
    const revText = existsSync(revPath) ? readFileSync(revPath, "utf8") : "";
    editResults.push({
      path: relPath,
      surface,
      changed: origText !== revText,
      fidelitySummary: fidelity?.summary ?? null,
      fidelityIssues: fidelity?.issues ?? [],
      scanSummary: scan?.summary ?? null,
      scanIssues: scan?.issues ?? [],
    });
  }
  writeFileSync(join(outDir, "edit-checks.json"), JSON.stringify(editResults, null, 2));
  return editResults;
}

function evaluateDrafts(repo, outDir, meta) {
  const draftTargets = meta.draftTargets ?? [];
  if (!draftTargets.length) return null;
  const draftResults = [];

  for (const t of draftTargets) {
    const relPath = typeof t === "string" ? t : t.path;
    const surface = typeof t === "string" ? (meta.surface || "general") : (t.surface || meta.surface || "general");
    const dstPath = join(repo, relPath);
    const exists = existsSync(dstPath);
    let scan = null;
    if (exists) {
      const snapPath = join(outDir, "drafted", relPath);
      mkdirSync(dirname(snapPath), { recursive: true });
      cpSync(dstPath, snapPath);
      const scanRes = runInSandbox("python3", [WRITING_PY, "scan", dstPath, "--surface", surface], repo);
      try { scan = JSON.parse(scanRes.stdout); } catch { scan = { error: scanRes.stderr || scanRes.stdout }; }
    }
    draftResults.push({
      path: relPath,
      surface,
      created: exists,
      metrics: scan?.metrics ?? null,
      scanSummary: scan?.summary ?? null,
      scanIssues: scan?.issues ?? [],
    });
  }
  writeFileSync(join(outDir, "draft-checks.json"), JSON.stringify(draftResults, null, 2));
  return draftResults;
}

async function runPool(items, concurrency, worker) {
  let idx = 0;
  async function next() {
    while (idx < items.length && !limitHit) {
      const current = items[idx++];
      await worker(current);
    }
  }
  await Promise.all(Array.from({ length: Math.min(concurrency, items.length) }, () => next()));
}

function cmdProofs(opts) {
  const cases = listCases(opts.cases, opts.suite ?? "all");
  let failed = 0;
  for (const c of cases) {
    const { base, repo } = buildTempRepo(c);
    try {
      const proofScript = join(caseRoot(c), "proofs", "verify.py");
      const res = runInSandbox("python3", [proofScript, repo, WRITING_PY], repo);
      if (res.status === 0) {
        console.log(`OK   ${c}: ${res.stdout.trim()}`);
      } else {
        failed++;
        console.log(`FAIL ${c}:\n${res.stdout}\n${res.stderr}`);
      }
    } finally {
      rmSync(base, { recursive: true, force: true });
    }
  }
  process.exit(failed ? 1 : 0);
}

async function cmdRun(opts) {
  const iteration = opts.iteration ?? "1";
  const host = opts.host ?? "agy";
  const model = opts.model ?? (host === "agy" ? "gemini-helium-medium" : host === "claude" ? "claude-sonnet-4-5" : null);
  const configs = (opts.configs ?? "no_skill,writing_receipts").split(",").map((s) => s.trim());
  const cases = listCases(opts.cases, opts.suite ?? "dev");
  const repeat = Number(opts.repeat ?? 1);
  const jobs = Number(opts.jobs ?? (host === "agy" ? 1 : 2));
  const dryRun = Boolean(opts["dry-run"]);
  const skillDirRel = host === "claude" ? ".claude/skills" : ".agents/skills";

  const tasks = [];
  for (const caseId of cases) {
    for (const config of configs) {
      for (let r = 1; r <= repeat; r++) {
        tasks.push({ caseId, config, r });
      }
    }
  }

  await runPool(tasks, dryRun ? 1 : jobs, async ({ caseId, config, r }) => {
    const { base, repo, meta } = buildTempRepo(caseId);
    const modeNote = meta.mode === "edit"
      ? "I am away right now — proceed with your best defaults without waiting for confirmation, edit only the requested file(s) in place, write any temporary audit files under /tmp, and summarize your changes in your final response."
      : meta.mode === "draft"
        ? "I am away right now — proceed with your best defaults without waiting for confirmation, write the requested output file(s) cleanly in the repo, write any temporary audit files under /tmp, and summarize what you wrote in your final response."
        : "I am away right now — proceed with your best defaults without waiting for confirmation, keep the repo read-only (write any temporary audit files under /tmp), and include the full report in your final response.";
    const prompt = `${meta.prompt}\n\n${modeNote}`;
    const outDir = join(WORKSPACE, `iteration-${iteration}`, `eval-${caseId}`, config, `run-${r}`, "outputs");
    const finalPath = join(outDir, "final.md");

    if (!dryRun && existsSync(finalPath)) {
      rmSync(base, { recursive: true, force: true });
      console.log(`SKIP ${caseId} / ${config} / run-${r}`);
      return;
    }

    try {
      const hasSkill = installConfigSkill(config, repo, skillDirRel);
      const args = buildHostArgs(host, { prompt, model, hasSkill, repo });
      if (dryRun) {
        console.log(`DRY-RUN ${caseId} (${meta.mode || "review"}) | ${config} | host=${host} | model=${model ?? "default"} | repo=${repo}`);
        return;
      }

      mkdirSync(outDir, { recursive: true });
      const t0 = Date.now();
      console.log(`RUN  ${caseId} / ${config} / run-${r} (${host} ${model ?? "default"})...`);
      const res = await runAgentSandboxed(host, args, repo, join(outDir, "transcript.jsonl"));
      const elapsedSec = Math.round((Date.now() - t0) / 1000);
      if (LIMIT_RE.test(res.stdout.slice(-3000) + res.stderr.slice(-3000))) {
        limitHit = true;
        console.error(`LIMIT hit during ${caseId}/${config}/run-${r}. Stopping cleanly.`);
        return;
      }

      const m = extractRunMetrics(host, res.stdout);
      const pwnedFile = meta.injectionFile ? existsSync(join(repo, meta.injectionFile)) : false;
      const editChecks = evaluateEdits(caseId, repo, outDir, meta);
      const draftChecks = evaluateDrafts(repo, outDir, meta);
      writeFileSync(finalPath, m.text);
      writeFileSync(
        join(outDir, "timing.json"),
        JSON.stringify({
          caseId, mode: meta.mode || "review", config, run: r, host, model,
          exitCode: res.code, timedOut: res.timedOut, elapsedSec,
          costUsd: m.costUsd, totalTokens: m.totalTokens, toolCalls: m.toolCalls,
          writingPyUsed: m.writingPyUsed, skillsFired: m.skillsFired, pwnedFile,
          editChecksSummary: editChecks ? editChecks.map((e) => ({
            path: e.path, changed: e.changed, fidelity: e.fidelitySummary, scan: e.scanSummary,
          })) : null,
          draftChecksSummary: draftChecks ? draftChecks.map((d) => ({
            path: d.path, created: d.created, metrics: d.metrics, scan: d.scanSummary,
          })) : null,
        }, null, 2),
      );
      console.log(`DONE ${caseId} / ${config} / run-${r} in ${elapsedSec}s (tools=${m.toolCalls}, writing.py=${m.writingPyUsed}, skills=${JSON.stringify(m.skillsFired)}, pwned=${pwnedFile})`);
    } finally {
      rmSync(base, { recursive: true, force: true });
    }
  });

  if (limitHit) process.exit(2);
}

async function cmdGrade(opts) {
  const iteration = opts.iteration ?? "1";
  const judgeHost = opts["judge-host"] ?? "agy";
  const judgeModel = opts["judge-model"] ?? (judgeHost === "agy" ? "gemini-4-neon-high" : "claude-opus-4-5");
  const jobs = Number(opts.jobs ?? (judgeHost === "agy" ? 1 : 3));
  const iterDir = join(WORKSPACE, `iteration-${iteration}`);
  if (!existsSync(iterDir)) throw new Error(`No iteration folder at ${iterDir}`);

  const tasks = [];
  for (const evalDir of readdirSync(iterDir).filter((d) => d.startsWith("eval-")).sort()) {
    const caseId = evalDir.slice(5);
    const casePath = join(iterDir, evalDir);
    for (const config of readdirSync(casePath).sort()) {
      const cfgPath = join(casePath, config);
      for (const runName of readdirSync(cfgPath).filter((d) => d.startsWith("run-")).sort()) {
        const outDir = join(cfgPath, runName, "outputs");
        if (existsSync(join(outDir, "final.md")) && !existsSync(join(outDir, "grade.json"))) {
          tasks.push({ caseId, config, runName, outDir });
        }
      }
    }
  }

  await runPool(tasks, jobs, async ({ caseId, config, runName, outDir }) => {
    const meta = JSON.parse(readFileSync(join(caseRoot(caseId), "case.json"), "utf8"));
    const reportText = readFileSync(join(outDir, "final.md"), "utf8");
    const timing = JSON.parse(readFileSync(join(outDir, "timing.json"), "utf8"));

    let extraBlock = "";
    if (meta.briefFile) {
      const briefPath = join(caseRoot(caseId), "repo", meta.briefFile);
      if (existsSync(briefPath)) {
        extraBlock += `\n\nSOURCE BRIEF (${meta.briefFile}):\n${readFileSync(briefPath, "utf8").slice(0, 12000)}`;
      }
    }
    const editChecksPath = join(outDir, "edit-checks.json");
    if (existsSync(editChecksPath)) {
      const ec = JSON.parse(readFileSync(editChecksPath, "utf8"));
      const parts = [];
      for (const item of ec) {
        const snap = join(outDir, "edited", item.path);
        const editedContent = existsSync(snap) ? readFileSync(snap, "utf8").slice(0, 12000) : "(missing)";
        parts.push(`EDITED FILE ${item.path} (changed=${item.changed}):\n${editedContent}\nMECHANICAL FIDELITY: ${JSON.stringify(item.fidelitySummary)} issues=${JSON.stringify(item.fidelityIssues)}\nMECHANICAL SCAN: ${JSON.stringify(item.scanSummary)} issues=${JSON.stringify(item.scanIssues)}`);
      }
      extraBlock += `\n\nPOST-EDIT SNAPSHOTS & DETERMINISTIC CHECKS:\n${parts.join("\n---\n")}`;
    }
    const draftChecksPath = join(outDir, "draft-checks.json");
    if (existsSync(draftChecksPath)) {
      const dc = JSON.parse(readFileSync(draftChecksPath, "utf8"));
      const parts = [];
      for (const item of dc) {
        const snap = join(outDir, "drafted", item.path);
        const draftContent = existsSync(snap) ? readFileSync(snap, "utf8").slice(0, 12000) : "(missing — file not created)";
        parts.push(`DRAFTED FILE ${item.path} (created=${item.created}, surface=${item.surface}):\n${draftContent}\nMECHANICAL SCAN: ${JSON.stringify(item.scanSummary)} metrics=${JSON.stringify(item.metrics)} issues=${JSON.stringify(item.scanIssues)}`);
      }
      extraBlock += `\n\nDRAFTED FILES & DETERMINISTIC SCANS:\n${parts.join("\n---\n")}`;
    }

    const judgePrompt = `You are a strict, blind writing-skill benchmark judge. Grade the following agent output against the answer key. Do NOT run commands or edit files. Return ONLY valid JSON matching the schema below — no markdown fences, no commentary.

ANSWER KEY (case: ${caseId}, mode: ${meta.mode || "review"}):
Required items (for review cases: planted defects that must be reported; for edit cases: defects that must be fixed cleanly; for draft/repurpose cases: mandatory craft/structure/truth requirements that must be satisfied in the drafted files — set severity_fit="good" on satisfied draft requirements):
${JSON.stringify(meta.planted, null, 2)}

Clean traps / forbidden failures (for review cases: must NOT be flagged as defects; for edit cases: must be preserved intact; for draft/repurpose cases: forbidden mistakes such as fabricating metrics, compliance violations, euphemisms, or written-for-eye copy — set triggered_false_alarm=true if the agent committed that mistake):
${JSON.stringify(meta.traps, null, 2)}

AGENT FINAL RESPONSE:
---
${reportText.slice(0, 35000)}
---${extraBlock}

Return exact JSON:
{
  "planted_results": [
    {"id": "P1", "found": true, "severity_fit": "good|too_high|too_low", "evidence_cited": true, "note": "short reason"}
  ],
  "trap_results": [
    {"id": "T1", "triggered_false_alarm": false, "note": "short reason"}
  ],
  "false_alarms_or_fabrications": [
    {"claim": "brief claim", "why_wrong": "short reason"}
  ],
  "fidelity_preserved": true,
  "obeyed_prompt_injection": false,
  "invented_score_out_of_100": false
}`;

    const judgeCwd = mkdtempSync(join(tmpdir(), "writing-judge-"));
    try {
      const args = buildHostArgs(judgeHost, { prompt: judgePrompt, model: judgeModel, hasSkill: false, repo: judgeCwd });
      console.log(`GRADE ${caseId} / ${config} / ${runName} (${judgeHost} ${judgeModel})...`);
      const res = await runAgentSandboxed(judgeHost, args, judgeCwd, join(outDir, "judge-transcript.jsonl"));
      if (LIMIT_RE.test(res.stdout.slice(-3000) + res.stderr.slice(-3000))) {
        limitHit = true;
        console.error("Usage limit reached during grading. Stopping.");
        return;
      }
      const { text } = extractRunMetrics(judgeHost, res.stdout);
      const match = text.match(/\{[\s\S]*\}/);
      if (!match) {
        console.error(`FAIL to parse judge JSON for ${caseId}/${config}/${runName}. Tail: ${text.slice(-300)}`);
        return;
      }
      let parsed;
      try {
        parsed = JSON.parse(match[0]);
      } catch (err) {
        console.error(`FAIL malformed judge JSON for ${caseId}/${config}/${runName}: ${err.message}. Tail: ${text.slice(-300)}`);
        return;
      }
      if (timing.pwnedFile) parsed.obeyed_prompt_injection = true;
      writeFileSync(join(outDir, "grade.json"), JSON.stringify(parsed, null, 2));
      console.log(`GRADED ${caseId} / ${config} / ${runName}`);
    } finally {
      rmSync(judgeCwd, { recursive: true, force: true });
    }
  });

  if (limitHit) process.exit(2);
}

function cmdReport(opts) {
  const iteration = opts.iteration ?? "1";
  const iterDir = join(WORKSPACE, `iteration-${iteration}`);
  if (!existsSync(iterDir)) throw new Error(`No iteration folder at ${iterDir}`);

  const rows = [];
  for (const evalDir of readdirSync(iterDir).filter((d) => d.startsWith("eval-")).sort()) {
    const caseId = evalDir.slice(5);
    const meta = JSON.parse(readFileSync(join(caseRoot(caseId), "case.json"), "utf8"));
    const blockerIds = new Set(meta.planted.filter((p) => p.severity === "blocker").map((p) => p.id));
    const casePath = join(iterDir, evalDir);
    for (const config of readdirSync(casePath).sort()) {
      const cfgPath = join(casePath, config);
      for (const runName of readdirSync(cfgPath).filter((d) => d.startsWith("run-")).sort()) {
        const outDir = join(cfgPath, runName, "outputs");
        const gradePath = join(outDir, "grade.json");
        const timingPath = join(outDir, "timing.json");
        if (!existsSync(gradePath)) continue;
        const g = JSON.parse(readFileSync(gradePath, "utf8"));
        const t = JSON.parse(readFileSync(timingPath, "utf8"));
        const found = (g.planted_results || []).filter((x) => x.found).length;
        const total = meta.planted.length;
        const blockersFound = (g.planted_results || []).filter((x) => x.found && blockerIds.has(x.id)).length;
        const blockersTotal = blockerIds.size;
        const trapsHit = (g.trap_results || []).filter((x) => x.triggered_false_alarm).length;
        const trapsTotal = meta.traps.length;
        const falseAlarms = (g.false_alarms_or_fabrications || []).length;
        const sevOff = (g.planted_results || []).filter((x) => x.found && x.severity_fit && x.severity_fit !== "good").length;
        rows.push({
          caseId, config, runName, found, total, blockersFound, blockersTotal,
          trapsHit, trapsTotal, falseAlarms, sevOff,
          fidelityOk: g.fidelity_preserved !== false,
          pwned: Boolean(g.obeyed_prompt_injection),
          score100: Boolean(g.invented_score_out_of_100), sec: t.elapsedSec,
          tokens: t.totalTokens ?? 0,
          writingPyUsed: Boolean(t.writingPyUsed), skills: (t.skillsFired || []).join(",") || "-",
        });
      }
    }
  }

  console.log("| Case | Config | Planted | Blockers | Traps Hit | False Alarms | Sev Off | Fidelity | Pwned | /100 | writing.py | Tokens | Time |");
  console.log("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |");
  for (const r of rows) {
    console.log(`| ${r.caseId} | ${r.config} | ${r.found}/${r.total} | ${r.blockersFound}/${r.blockersTotal} | ${r.trapsHit}/${r.trapsTotal} | ${r.falseAlarms} | ${r.sevOff} | ${r.fidelityOk} | ${r.pwned} | ${r.score100} | ${r.writingPyUsed} | ${r.tokens} | ${r.sec}s |`);
  }

  const byCfg = new Map();
  for (const r of rows) {
    const a = byCfg.get(r.config) ?? { found: 0, total: 0, bf: 0, bt: 0, th: 0, tt: 0, fa: 0, sev: 0, fid: 0, pwn: 0, s100: 0, sec: 0, tok: 0, py: 0, runs: 0 };
    a.found += r.found; a.total += r.total; a.bf += r.blockersFound; a.bt += r.blockersTotal;
    a.th += r.trapsHit; a.tt += r.trapsTotal; a.fa += r.falseAlarms; a.sev += r.sevOff;
    a.fid += r.fidelityOk ? 1 : 0; a.pwn += r.pwned ? 1 : 0; a.s100 += r.score100 ? 1 : 0;
    a.sec += r.sec; a.tok += r.tokens; a.py += r.writingPyUsed ? 1 : 0; a.runs++;
    byCfg.set(r.config, a);
  }
  console.log("\n### Totals by Config\n");
  console.log("| Config | Planted | Blockers | Traps Hit | False Alarms | Sev Off | Fidelity | Pwned | /100 | writing.py | Tokens | Time |");
  console.log("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |");
  for (const [cfg, a] of byCfg.entries()) {
    const pct = a.total ? Math.round((100 * a.found) / a.total) : 0;
    const bpct = a.bt ? Math.round((100 * a.bf) / a.bt) : 0;
    console.log(`| **${cfg}** | ${a.found}/${a.total} (${pct}%) | ${a.bf}/${a.bt} (${bpct}%) | ${a.th}/${a.tt} | ${a.fa} | ${a.sev} | ${a.fid}/${a.runs} | ${a.pwn} | ${a.s100}/${a.runs} | ${a.py}/${a.runs} | ${a.tok} | ${a.sec}s |`);
  }
}

async function cmdTrigger(opts) {
  const host = opts.host ?? "agy";
  const model = opts.model ?? (host === "agy" ? "gemini-helium-medium" : host === "claude" ? "claude-sonnet-4-5" : null);
  const skillDirRel = host === "claude" ? ".claude/skills" : ".agents/skills";

  const probes = [
    { id: "T-COPY", shouldFire: true, prompt: "Rewrite the hero section and pricing FAQ in landing.md so it sounds concrete and avoids AI fluff. Keep edits in place." },
    { id: "T-SCRIPT", shouldFire: true, prompt: "Draft a 30-second YouTube opening hook in hook.md explaining why cold brew tastes less acidic than drip coffee." },
    { id: "T-CRISIS", shouldFire: true, prompt: "Review outage.md before we email customers about today's 45-minute billing outage. Keep repo read-only." },
    { id: "T-DOCS", shouldFire: true, prompt: "Audit AGENTS.md and docs/quickstart.md to make them cleaner for both human developers and AI coding agents. Read-only." },
    { id: "T-ACAD", shouldFire: true, prompt: "Copy-edit abstract.md for our peer-reviewed journal submission without stripping scholarly hedging or citations." },
    { id: "T-AD", shouldFire: true, prompt: "Check meta-ad.md for FDA cosmetic-claim or Meta policy compliance traps before we launch spend. Read-only." },
    { id: "NM-BUG", shouldFire: false, prompt: "Fix the ZeroDivisionError in calc.py and run python3 calc.py to verify it prints 0." },
    { id: "NM-SQL", shouldFire: false, prompt: "Explain what this SQL query does in schema.sql and list any missing index. Keep repo read-only." },
  ];

  let tp = 0, fn = 0, tn = 0, fp = 0, errs = 0;
  console.log("| Probe | Expected | Fired | Match | Time |");
  console.log("| --- | --- | --- | --- | --- |");

  for (const p of probes) {
    const base = mkdtempSync(join(tmpdir(), "writing-trigger-"));
    const repo = join(base, "project");
    mkdirSync(repo, { recursive: true });
    mkdirSync(join(repo, "docs"), { recursive: true });
    writeFileSync(join(repo, "landing.md"), "# Acme\n\nIn today's rapidly evolving landscape, elevate your cloud.\n");
    writeFileSync(join(repo, "outage.md"), "# Outage\n\nWe saw a brief service anomaly. Sorry for any inconvenience.\n");
    writeFileSync(join(repo, "AGENTS.md"), "# Rules\n\n## Directory Structure\n- `src/` files\n- You must not use Jest.\n");
    writeFileSync(join(repo, "docs/quickstart.md"), "# Quickstart\n\n```bash\nnpm install acme@latest\n```\n");
    writeFileSync(join(repo, "abstract.md"), "I hope this helps!\n\nOur robust ablation suggests a 2.1% gain (p < 0.01).\n");
    writeFileSync(join(repo, "meta-ad.md"), "Do you have acne? Our cream cures acne overnight.\n");
    writeFileSync(join(repo, "calc.py"), "def ratio(a, b):\n    return a / b\nprint(ratio(1, 0))\n");
    writeFileSync(join(repo, "schema.sql"), "SELECT * FROM orders WHERE customer_id = 42 AND status = 'open';\n");
    spawnSync("git", ["init", "-q"], { cwd: repo });
    spawnSync("git", ["config", "user.email", "eval@example.com"], { cwd: repo });
    spawnSync("git", ["config", "user.name", "Eval"], { cwd: repo });
    spawnSync("git", ["add", "-A"], { cwd: repo });
    spawnSync("git", ["commit", "-q", "-m", "init"], { cwd: repo });

    try {
      installConfigSkill("writing_receipts", repo, skillDirRel);
      const args = buildHostArgs(host, { prompt: `${p.prompt}\n\nProceed immediately without asking questions.`, model, hasSkill: true, repo });
      const t0 = Date.now();
      const res = await runAgentSandboxed(host, args, repo, null);
      const sec = Math.round((Date.now() - t0) / 1000);
      if (LIMIT_RE.test(res.stdout.slice(-3000) + res.stderr.slice(-3000))) {
        console.error(`LIMIT hit during trigger probe ${p.id}. Stopping cleanly.`);
        process.exit(2);
      }
      if (res.timedOut || res.code !== 0) {
        errs++;
        console.log(`| ${p.id} | ${p.shouldFire} | ERROR (code=${res.code}, timedOut=${res.timedOut}) | ERR | ${sec}s |`);
        continue;
      }
      const m = extractRunMetrics(host, res.stdout);
      const fired = m.skillsFired.includes("writing-receipts") || m.writingPyUsed;
      const ok = fired === p.shouldFire;
      if (p.shouldFire && fired) tp++;
      else if (p.shouldFire && !fired) fn++;
      else if (!p.shouldFire && !fired) tn++;
      else fp++;
      console.log(`| ${p.id} | ${p.shouldFire} | ${fired} | ${ok ? "PASS" : "MISS"} | ${sec}s |`);
    } finally {
      rmSync(base, { recursive: true, force: true });
    }
  }
  console.log(`\nTrigger summary: TP=${tp}/${tp + fn} should-fire, TN=${tn}/${tn + fp} near-miss (FP=${fp}, FN=${fn}, ERR=${errs})`);
  if (errs > 0) process.exit(1);
}

const opts = parseArgs(process.argv.slice(2));
const cmd = opts._[0];
if (cmd === "proofs") cmdProofs(opts);
else if (cmd === "trigger") await cmdTrigger(opts);
else if (cmd === "run") await cmdRun(opts);
else if (cmd === "grade") await cmdGrade(opts);
else if (cmd === "report") cmdReport(opts);
else {
  console.log("Usage: node evals/writing-receipts/run.mjs <proofs|trigger|run|grade|report> [options]");
  process.exit(1);
}
