// The agent hosts (Claude Code and Codex), the sandbox every agent and fixture command runs in, and the
// stop when an account's usage limit is reached.

import { spawn, spawnSync } from "node:child_process";
import { realpathSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { HERE, ROOT } from "./cases.mjs";

// Hosted features an audit must not reach, so runs stay local and comparable.
export const BLOCKED_TOOLS = [
  "WebSearch", "WebFetch", "Artifact", "ArtifactComments", "ArtifactData", "RemoteTrigger", "CronCreate",
  "PushNotification", "DesignSync", "SendToProject", "SendToProjectContext", "Workflow",
  // A wake-up timer left set after the audit keeps the process idle for up to 30 minutes.
  "ScheduleWakeup",
];

// A run is a whole audit, so it's slower and costlier than a PR review. Change these with the
// environment variables, and say so when reporting a result.
const RUN_TIMEOUT_MS = Number(process.env.RUN_TIMEOUT_MIN ?? 60) * 60_000;
const MAX_BUDGET_USD = process.env.MAX_BUDGET_USD ?? "40";

// Agents and fixture code run under a sandbox profile that denies writes outside temp folders and the
// host's own state and caches: Claude Code under the review-receipts profile, Codex under its own.
const REAL_HOME = realpathSync(homedir());
const REAL_ROOT = realpathSync(ROOT);
const sandboxArgs = (profile, extra = []) => ["-f", profile, "-D", `HOME=${REAL_HOME}`, ...extra];
const SANDBOX = sandboxArgs(join(ROOT, "evals/review-receipts/sandbox.sb"));
const AUDIT_SANDBOX_EXTRA = ["-D", `REPO_ROOT=${REAL_ROOT}`];

// Hosted features an audit in Codex must not reach, the counterpart of BLOCKED_TOOLS. Plugins also bring
// their own skills, which would change what both configurations see.
const CODEX_DISABLED = ["plugins", "apps", "browser_use", "in_app_browser", "computer_use", "image_generation"];

// The agent host. Claude Code reads project skills from .claude/skills, Codex from .agents/skills.
export const HOSTS = {
  claude: {
    name: "claude",
    sandbox: sandboxArgs(join(HERE, "sandbox-claude.sb"), AUDIT_SANDBOX_EXTRA),
    skillDir: ".claude/skills",
    model: "claude-sonnet-5-5",
    args: ({ prompt, model, skill }) => [
      "-p", prompt,
      "--model", model,
      "--setting-sources", "project",
      "--strict-mcp-config",
      "--no-session-persistence",
      "--permission-mode", "bypassPermissions",
      "--disallowedTools", BLOCKED_TOOLS.join(","),
      "--max-budget-usd", MAX_BUDGET_USD,
      "--output-format", "stream-json",
      "--verbose",
      ...(skill ? [] : ["--disable-slash-commands"]),
    ],
  },
  // Codex's own sandbox is off, because macOS can't start a sandbox inside another: sandbox-codex.sb is the
  // sandbox. Sessions are kept, not ephemeral, because the JSON stream leaves out subagents' work and
  // tokens, which only their session files hold. The user's config, MCP servers and plugins aren't loaded.
  // With no --model, Codex uses its own default model, which timing.json records.
  codex: {
    name: "codex",
    sandbox: sandboxArgs(join(HERE, "sandbox-codex.sb"), AUDIT_SANDBOX_EXTRA),
    skillDir: ".agents/skills",
    model: null,
    args: ({ prompt, model, repo }) => [
      "exec",
      "--json",
      "--ignore-user-config",
      "--dangerously-bypass-approvals-and-sandbox",
      "-c", 'web_search="disabled"',
      ...CODEX_DISABLED.flatMap((feature) => ["--disable", feature]),
      "-C", repo,
      ...(model ? ["--model", model] : []),
      prompt,
    ],
  },
  // Antigravity CLI (agy) reads project skills from .agents/skills/ and runs under sandbox-agy.sb.
  agy: {
    name: "agy",
    sandbox: sandboxArgs(join(HERE, "sandbox-agy.sb"), AUDIT_SANDBOX_EXTRA),
    skillDir: ".agents/skills",
    model: "gemini-4-carbon-medium",
    args: ({ prompt, model, skill }) => [
      "-p", prompt,
      ...(model ? ["--model", model] : []),
      "--dangerously-skip-permissions",
      "--output-format", "stream-json",
      ...(skill ? [] : ["--disable-slash-commands"]),
    ],
  },
};

// Starts an agent under its host's sandbox, kills its whole process group at the time limit, and saves stdout.
export function runAgent(host, args, cwd, transcriptPath) {
  return new Promise((done) => {
    const child = spawn("sandbox-exec", [...host.sandbox, host.name, ...args], { cwd, detached: true, stdio: ["ignore", "pipe", "pipe"] });
    let stdout = "";
    let stderr = "";
    let timedOut = false;
    child.stdout.on("data", (chunk) => { stdout += chunk; });
    child.stderr.on("data", (chunk) => { stderr += chunk; });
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

// A fixture's test or proof command, under the same sandbox as Claude Code.
export function runInSandbox(command, cwd) {
  return spawnSync("sandbox-exec", [...SANDBOX, "sh", "-c", command], { cwd, encoding: "utf8" });
}

// Once any agent reports a used-up plan, no further run or grading starts in this command.
const LIMIT_MESSAGE = /hit your .*limit|usage_limit_reached|quota.*exceeded/i;
export const LIMIT_STOP = "Usage limit reached. Stopping. Rerun the same command after it resets.";
let limitHit = false;

export const limitReached = () => limitHit;

// True if the end of any of these outputs reports a usage limit. Also stops runs that haven't started.
export function hitUsageLimit(...outputs) {
  const hit = outputs.some((output) => LIMIT_MESSAGE.test(output.slice(-3000)));
  if (hit) limitHit = true;
  return hit;
}
