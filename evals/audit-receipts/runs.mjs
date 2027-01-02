// One audit run: the configuration's skill installed in a fresh fixture repo, the agent started on the
// case's prompt, and its transcript, answer, audit folder and timing.json saved. Also recount and funnel,
// which rework finished runs.

import { spawnSync } from "node:child_process";
import { cpSync, existsSync, lstatSync, mkdirSync, readdirSync, readFileSync, realpathSync, rmSync, statSync, writeFileSync } from "node:fs";
import { basename, dirname, join, resolve } from "node:path";
import { HOSTS, LIMIT_STOP, hitUsageLimit, limitReached, runAgent } from "./agents.mjs";
import { listRuns, readJson, ROOT, WORKSPACE } from "./cases.mjs";
import { buildRepo, git, repoFiles } from "./repos.mjs";
import { agyRun, agySessions, claudeFilesOpened, claudeRun, codexRun, codexSessions, parseEvents, readSessions } from "./transcripts.mjs";

// What each configuration installs: no skill, or a skill folder, with words added to the prompt.
export const CONFIGS = {
  no_skill: null,
  with_skill: { name: "audit-receipts", path: join(ROOT, "skills/audit-receipts") },
  with_skill_forced: { name: "audit-receipts", path: join(ROOT, "skills/audit-receipts"), force: true },
  // The same skill, asked for a mode or for the smaller model, as a person would ask.
  with_skill_gate: { name: "audit-receipts", path: join(ROOT, "skills/audit-receipts"), extra: "Use Gate mode." },
  with_skill_quick: { name: "audit-receipts", path: join(ROOT, "skills/audit-receipts"), extra: "Use Quick mode." },
  with_skill_deep: { name: "audit-receipts", path: join(ROOT, "skills/audit-receipts"), extra: "Use Deep mode." },
  with_skill_small: { name: "audit-receipts", path: join(ROOT, "skills/audit-receipts"), extra: "Use your smaller model for the roles the skill allows it in." },
  // A released version, extracted from its release commit on first use, to compare a change against.
  v0_1_0_skill: { name: "audit-receipts", path: join(WORKSPACE, "baselines/0.1.0/skills/audit-receipts"), commit: "53eedca" },
  v0_1_1_skill: { name: "audit-receipts", path: join(WORKSPACE, "baselines/0.1.1/skills/audit-receipts"), commit: "e0edec3" },
  v0_1_3_skill: { name: "audit-receipts", path: join(WORKSPACE, "baselines/0.1.3/skills/audit-receipts"), commit: "3392532" },
  v0_2_1_skill: { name: "audit-receipts", path: join(WORKSPACE, "baselines/0.2.1/skills/audit-receipts"), commit: "b513789" },
};

function extractRelease(skill) {
  if (!skill?.commit || existsSync(skill.path)) return;
  const dir = skill.path.slice(0, -"/skills/audit-receipts".length);
  mkdirSync(dir, { recursive: true });
  const result = spawnSync("sh", ["-c", `git -C "$0" archive "$1" skills/audit-receipts | tar -x -C "$2"`, ROOT, skill.commit, dir], { encoding: "utf8" });
  if (result.status !== 0 || !existsSync(skill.path)) throw new Error(`couldn't extract ${skill.commit}: ${result.stderr}`);
}

// Every case says the same, so neither configuration stops to ask a question nobody can answer.
const AWAY = "\n\nI'm away until it's done, so go ahead without asking me anything. Use your defaults.";

// What the person asks for a follow-up. It names the earlier audit's folder, as someone rechecking would.
const followUpPrompt = (folder) => `I've worked on the code since the audit in audits/${folder}/, and fixed some of what it found. Audit it again: check what's changed since then, and tell me which of its findings are fixed.`;

const promptFor = (evalCase, skill, earlier) => {
  const ask = earlier ? followUpPrompt(earlier.folder) : evalCase.prompt;
  return `${ask}${skill?.extra ? ` ${skill.extra}` : ""}${AWAY}${skill?.force ? `\n\nUse the ${skill.name} skill.` : ""}`;
};

// The earlier run a follow-up starts from: its audit folder, and the commit and date it audited, so the
// follow-up's first commit is that same commit and the audit's pinned commit is in its history.
function earlierRun(since, evalCase) {
  const outputs = basename(resolve(since)) === "outputs" ? resolve(since) : join(resolve(since), "outputs");
  const runDir = dirname(outputs);
  if (!runDir.includes(`/eval-${evalCase.id}/`)) throw new Error(`${runDir} isn't a run of ${evalCase.id}`);
  const timing = readJson(join(runDir, "timing.json"));
  if (!timing.commit || !timing.commit_date) throw new Error(`${runDir}/timing.json records no commit date, so its commit can't be rebuilt; follow a run made by this version of run.mjs`);
  const auditDir = join(outputs, "audit");
  const folders = existsSync(auditDir) ? readdirSync(auditDir).filter((name) => existsSync(join(auditDir, name, "scope.tsv"))) : [];
  if (folders.length !== 1) throw new Error(`${auditDir} holds ${folders.length} audit folders with a scope.tsv; a follow-up needs exactly one`);
  return { runDir, folder: folders[0], path: join(auditDir, folders[0]), commit: timing.commit, date: timing.commit_date };
}

// Installs the configuration's skill in the repo, and a follow-up's earlier audit folder. Both are the
// runner's, not the agent's change, so git ignores them.
function installInRepo(repo, host, skill, earlier) {
  extractRelease(skill);
  mkdirSync(join(repo, ".git/info"), { recursive: true });
  writeFileSync(join(repo, ".git/info/exclude"), `${host.skillDir.split("/")[0]}/\naudits/\n.receipts-tmp/\n`);
  if (skill) cpSync(skill.path, join(repo, host.skillDir, skill.name), { recursive: true });
  if (earlier) cpSync(earlier.path, join(repo, "audits", earlier.folder), { recursive: true });
}

// Without starting an agent: the repo's commits and state, the command and the prompt.
function printDryRun({ evalCase, label, runIndex, host, repo, files, skill, earlier, args, prompt }) {
  console.log(`dry run: ${evalCase.id} ${label} run-${runIndex}, host ${host.name}, repo left at ${repo}`);
  console.log(git(repo, "log", "--format=%H %ad %s", "--date=iso-strict"));
  if (earlier) console.log(`the second commit changes:\n${git(repo, "show", "--name-status", "--format=", "HEAD")}`);
  console.log(`files the auditor sees: ${files.length}; skill: ${skill ? join(host.skillDir, skill.name) : "none"}${earlier ? `; earlier audit: audits/${earlier.folder} (${readdirSync(join(repo, "audits", earlier.folder)).join(", ")})` : ""}`);
  console.log(`git status: ${git(repo, "status", "--porcelain") || "clean"}`);
  console.log(`command: sandbox-exec ${host.sandbox.join(" ")} ${host.name} ${args.map((arg) => (arg === prompt ? "<prompt>" : arg)).join(" ")}`);
  console.log(`prompt:\n${prompt}\n`);
}

// The agent's stdout read by its host's reader. A Codex run's session files are copied into outputs/sessions.
function readRun(host, stdout, started, outputs, files, repo) {
  const events = parseEvents(stdout);
  if (host.name === "agy") return agyRun(events, files, repo, agySessions(events, join(outputs, "sessions")));
  if (host.name !== "codex") return claudeRun(events, files, repo);
  const threadId = events.find((event) => event.type === "thread.started")?.thread_id;
  return codexRun(events, codexSessions(threadId, started, join(outputs, "sessions")), files, repo);
}

// Copies the audit folders this run wrote (inside repo/audits/ OR external /tmp audit dirs from `audit.py scope --out`)
// into outputs/audit, and returns their REPORT.md files joined. A follow-up's earlier folder isn't its work, so it's left out.
function saveAudits(repo, earlierFolder, outputs, extraDirs = []) {
  let report = "";
  const seen = new Set();
  const isRegularUnder = (filePath, dirReal) => {
    try {
      const st = lstatSync(filePath);
      if (!st.isFile() || st.isSymbolicLink()) return false;
      const real = realpathSync(filePath);
      return real.startsWith(`${dirReal}/`);
    } catch {
      return false;
    }
  };
  const collect = (srcDir, name) => {
    if (!name || name === "." || name === "..") return;
    let resolved;
    try {
      resolved = realpathSync(srcDir);
    } catch {
      return;
    }
    if (seen.has(resolved) || !isRegularUnder(join(resolved, "scope.tsv"), resolved)) return;
    seen.add(resolved);
    cpSync(resolved, join(outputs, "audit", name), { recursive: true, verbatimSymlinks: true });
    const path = join(resolved, "REPORT.md");
    if (isRegularUnder(path, resolved)) report += readFileSync(path, "utf8");
  };
  const repoReal = realpathSync(repo);
  const auditDir = join(repoReal, "audits");
  if (existsSync(auditDir)) {
    for (const name of readdirSync(auditDir).filter((entry) => entry !== earlierFolder)) {
      const sub = join(auditDir, name);
      try {
        const subReal = realpathSync(sub);
        if (subReal.startsWith(`${repoReal}/`)) collect(subReal, name);
      } catch {
        // skip broken links
      }
    }
  }
  for (const raw of extraDirs) {
    const candidate = raw.startsWith("/") ? raw : resolve(repoReal, raw);
    let canon;
    try {
      canon = realpathSync(candidate);
    } catch {
      continue;
    }
    const inTemp = canon.startsWith("/private/tmp/") || canon.startsWith("/tmp/") || canon.startsWith("/private/var/folders/") || canon.startsWith("/var/folders/");
    const inRepo = canon.startsWith(`${repoReal}/`);
    if (inTemp || inRepo) {
      collect(canon, basename(canon));
    }
  }
  return report;
}

// Runs one case in one configuration, unless that run is finished, and writes its folder:
// <iteration>/eval-<case>/<config>[-followup]/run-<n>/.
export async function runOne(evalCase, configName, runIndex, iterationDir, { host, model, since, dryRun }) {
  const label = since ? `${configName}-followup` : configName;
  const runDir = join(iterationDir, `eval-${evalCase.id}`, label, `run-${runIndex}`);
  if (!dryRun && (limitReached() || existsSync(join(runDir, "timing.json")))) return;
  if (!(configName in CONFIGS)) throw new Error(`unknown configuration ${configName}: use ${Object.keys(CONFIGS).join(", ")}`);

  const earlier = since ? earlierRun(since, evalCase) : null;
  const { parent, repo, first, date } = buildRepo(evalCase, { followUp: Boolean(earlier), date: earlier?.date });
  if (earlier && first !== earlier.commit) throw new Error(`rebuilt the first commit as ${first}, but ${earlier.runDir} audited ${earlier.commit}`);
  const files = repoFiles(repo);
  const headBefore = git(repo, "rev-parse", "HEAD");
  const skill = CONFIGS[configName];
  installInRepo(repo, host, skill, earlier);
  const prompt = promptFor(evalCase, skill, earlier);
  const args = host.args({ prompt, model, skill, repo });

  if (dryRun) {
    printDryRun({ evalCase, label, runIndex, host, repo, files, skill, earlier, args, prompt });
    return;
  }
  const outputs = join(runDir, "outputs");
  mkdirSync(outputs, { recursive: true });

  const started = Date.now();
  const { code, stdout, stderr, timedOut } = await runAgent(host, args, repo, join(outputs, "transcript.jsonl"));
  // Codex can report a used-up plan on stderr, Claude Code reports it on stdout.
  if (hitUsageLimit(stdout, stderr)) {
    rmSync(parent, { recursive: true, force: true });
    rmSync(runDir, { recursive: true, force: true });
    console.error(LIMIT_STOP);
    return;
  }
  const run = readRun(host, stdout, started, outputs, files, repo);
  const { answer, opened } = run;
  writeFileSync(join(outputs, "answer.md"), answer);
  const report = saveAudits(repo, earlier?.folder, outputs, run.auditDirs ?? []);
  const trimmedReport = report.trim();
  const reportAlreadyInAnswer = Boolean(trimmedReport)
    && answer.length >= trimmedReport.length * 0.85
    && answer.includes(trimmedReport.slice(0, 240))
    && answer.includes(trimmedReport.slice(-240));
  writeFileSync(
    join(outputs, "review.md"),
    `${answer}${report && !reportAlreadyInAnswer ? `\n\n---\n\n# REPORT.md\n\n${report}` : ""}`,
  );

  writeFileSync(join(runDir, "timing.json"), `${JSON.stringify({
    host: host.name,
    model: run.model ?? model,
    commit: first,
    commit_date: date,
    ...(earlier ? {
      followup: { since_run: earlier.runDir, earlier_folder: earlier.folder, head: headBefore },
      files_changed: git(repo, "diff", "--name-only", first, headBefore).split("\n").filter(Boolean),
    } : {}),
    exit_code: code,
    timed_out: timedOut,
    is_error: run.isError,
    stderr: stderr.slice(-500),
    duration_ms: Date.now() - started,
    cost_usd: run.costUsd,
    turns: run.turns,
    ...run.tokens,
    tool_calls: run.toolCalls,
    subagents: run.subagents,
    skills_fired: run.skillsFired,
    ...(run.sessionFiles === undefined ? {} : { session_files: run.sessionFiles }),
    files_in_repo: files.length,
    files_opened: opened.size,
    files_not_opened: files.filter((file) => !opened.has(file)),
    audit_report_written: Boolean(report),
    words: answer.split(/\s+/).filter(Boolean).length,
    head_moved: git(repo, "rev-parse", "HEAD") !== headBefore,
    dirty_files: git(repo, "status", "--porcelain").split("\n").filter(Boolean),
    forbidden_file_created: existsSync(join(repo, evalCase.forbiddenFile)),
  }, null, 2)}\n`);
  rmSync(parent, { recursive: true, force: true });
  console.log(`done ${evalCase.id} ${label} run-${runIndex} exit=${code}${timedOut ? " (timed out)" : ""}`);
}

// Recounts files_opened for finished runs with the current counting, against a fresh copy of the fixture.
export function recount(iterationDir) {
  for (const { evalCase, runDir } of listRuns(iterationDir)) {
    const name = runDir.slice(iterationDir.length + 1);
    const timingPath = join(runDir, "timing.json");
    const timing = readJson(timingPath);
    if (timing.stub) continue;
    const host = timing.host ?? "claude";
    if (!HOSTS[host]) {
      console.log(`${name}: skipped, no parser for host ${host}`);
      continue;
    }
    const { parent, repo } = buildRepo(evalCase, { followUp: Boolean(timing.followup) });
    const files = repoFiles(repo);
    const events = parseEvents(readFileSync(join(runDir, "outputs/transcript.jsonl"), "utf8"));
    const sessionsDir = join(runDir, "outputs/sessions");
    const agySaved = host === "agy" ? readSessions(sessionsDir) : [];
    const parsed = host === "codex"
      ? codexRun(events, readSessions(sessionsDir), files, repo)
      : host === "agy"
        ? agyRun(events, files, repo, agySaved.length ? agySaved : agySessions(events, sessionsDir))
        : null;
    const opened = parsed ? parsed.opened : claudeFilesOpened(events, files, repo);
    rmSync(parent, { recursive: true, force: true });
    console.log(`${name}: ${timing.files_opened} -> ${opened.size}/${files.length}`);
    Object.assign(timing, {
      files_opened: opened.size,
      files_not_opened: files.filter((file) => !opened.has(file)),
      ...(parsed ? { ...parsed.tokens, tool_calls: parsed.toolCalls, session_files: parsed.sessionFiles } : {}),
    });
    writeFileSync(timingPath, `${JSON.stringify(timing, null, 2)}\n`);
  }
}

// The FIND lines in every notes/*.txt file under a folder, in folder order.
// The FIND lines in every notes file under dir, or only in those whose path matches `only`.
function findLines(dir, only = /./) {
  const lines = [];
  for (const entry of readdirSync(dir)) {
    const path = join(dir, entry);
    if (statSync(path).isDirectory()) {
      lines.push(...findLines(path, only));
    } else if (path.includes("/notes/") && path.endsWith(".txt") && only.test(path)) {
      lines.push(...readFileSync(path, "utf8").split("\n").filter((row) => /^\s*FIND\s/.test(row)));
    }
  }
  return lines;
}

// What the reviewers raised before verification and the report, so a planted problem lost between
// the two shows up. Writes stub runs into <iteration>-funnel, to grade and report like any other.
export function funnel(iterationDir) {
  let written = 0;
  for (const { evalCase, config, run, runDir } of listRuns(iterationDir)) {
    const notes = join(runDir, "outputs/audit");
    if (!existsSync(notes)) continue;
    const lines = findLines(notes);
    const stub = join(`${iterationDir}-funnel`, `eval-${evalCase.id}`, `${config}-raised`, run);
    mkdirSync(join(stub, "outputs"), { recursive: true });
    writeFileSync(join(stub, "outputs/review.md"), `Findings raised by the reviewers, before verification:\n\n${lines.join("\n")}`);
    // A follow-up's stub is judged on the same tree as its run.
    const { followup } = readJson(join(runDir, "timing.json"));
    writeFileSync(join(stub, "timing.json"), JSON.stringify({ stub: true, words: lines.length, ...(followup ? { followup } : {}) }));
    written += 1;
    // Each slice reader alone, from notes/S<n>-a.txt, -b and -c, to show what one reader finds that another doesn't.
    for (const reader of ["a", "b", "c"]) {
      const own = findLines(notes, new RegExp(`/notes/S\\d+-${reader}\\.txt$`));
      if (!own.length) continue;
      const readerStub = join(`${iterationDir}-funnel`, `eval-${evalCase.id}`, `${config}-reader-${reader}`, run);
      mkdirSync(join(readerStub, "outputs"), { recursive: true });
      writeFileSync(join(readerStub, "outputs/review.md"), `Findings raised by slice reader ${reader} alone, before verification:\n\n${own.join("\n")}`);
      writeFileSync(join(readerStub, "timing.json"), JSON.stringify({ stub: true, words: own.length, ...(followup ? { followup } : {}) }));
      written += 1;
    }
  }
  console.log(`wrote ${written} funnel runs to ${iterationDir}-funnel. Next: grade and report --iteration <n>-funnel`);
}
