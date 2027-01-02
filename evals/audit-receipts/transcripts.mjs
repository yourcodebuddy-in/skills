// Reads an agent's transcript into what a run records in timing.json: the answer, the cost and tokens,
// the tool calls, and which of the repo's files any agent saw. One reader for Claude Code's stream-json,
// one for Codex's --json stream and session files.

import { existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from "node:fs";
import { homedir } from "node:os";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

// One JSON event per line. A line that isn't JSON is skipped.
export function parseEvents(stdout) {
  return stdout.split("\n").filter(Boolean).flatMap((line) => {
    try { return [JSON.parse(line)]; } catch { return []; }
  });
}

// Which of the repo's files any agent saw. A file counts if a tool call names it, or if one of its
// distinctive lines (at least DISTINCTIVE_LINE characters) comes back in a tool result, which catches files
// read through a glob or a loop. Naming a file in a search, or a grep that prints one of its lines, counts
// too, so this is an upper bound on what was read: a file it misses was certainly never opened.
const DISTINCTIVE_LINE = 30;
function filesNamedOrShown(inputs, results, files, repo) {
  const opened = new Set();
  for (const file of files) {
    const lines = readFileSync(join(repo, file), "utf8").split("\n").map((line) => line.trim()).filter((line) => line.length >= DISTINCTIVE_LINE);
    if (inputs.some((text) => text.includes(file)) || lines.some((line) => results.includes(line))) opened.add(file);
  }
  return opened;
}

// Tracks per-file line-range exposure (1-based contiguous spans of distinctive lines seen in tool results).
export function filesLineRangesOpened(results, files, repo) {
  const exposure = {};
  for (const file of files) {
    const rawLines = readFileSync(join(repo, file), "utf8").split("\n");
    const hitLines = [];
    for (let i = 0; i < rawLines.length; i += 1) {
      const trimmed = rawLines[i].trim();
      if (trimmed.length >= DISTINCTIVE_LINE && results.includes(trimmed)) hitLines.push(i + 1);
    }
    if (!hitLines.length) continue;
    const ranges = [];
    let start = hitLines[0];
    let prev = hitLines[0];
    for (const ln of hitLines.slice(1)) {
      if (ln <= prev + 5) {
        prev = ln;
      } else {
        ranges.push([start, prev]);
        start = ln;
        prev = ln;
      }
    }
    ranges.push([start, prev]);
    exposure[file] = ranges;
  }
  return exposure;
}

// Extract external --out audit folders from unescaped command strings and outputs across all hosts.
function extractAuditDirs(commands, results) {
  const dirs = new Set();
  for (const text of commands) {
    for (const m of String(text).matchAll(/audit\.py\s+scope\b[^\n]*?--out\s+(?:"([^"]+)"|'([^']+)'|([^\s'"]+))/g)) {
      const target = m[1] || m[2] || m[3];
      if (target) dirs.add(target);
    }
  }
  for (const m of String(results).matchAll(/wrote\s+(\/[^\s]+?)\/(?:scope\.tsv|REPORT\.md)\b/g)) dirs.add(m[1]);
  return [...dirs];
}

// Claude Code's stream-json, reduced to what runOne records.
export function claudeRun(events, files, repo) {
  const result = events.findLast((event) => event.type === "result") ?? {};
  const mainParts = events.filter((event) => event.type === "assistant" && !event.parent_tool_use_id).flatMap((event) => event.message?.content ?? []);
  const toolUses = events.filter((event) => event.type === "assistant").flatMap((event) => event.message?.content ?? []).filter((part) => part.type === "tool_use");
  const allParts = events.filter((event) => event.type === "assistant" || event.type === "user").flatMap((event) => event.message?.content ?? []);
  const toolUseParts = allParts.filter((part) => part.type === "tool_use");
  const inputs = toolUseParts.map((part) => JSON.stringify(part.input ?? {}));
  const rawCommands = toolUseParts.map((part) => textOf(part.input ?? {}));
  const resultsText = allParts.filter((part) => part.type === "tool_result")
    .map((part) => (typeof part.content === "string" ? part.content : (part.content ?? []).map((item) => item.text ?? "").join("\n")))
    .join("\n");
  const usage = result.usage ?? {};
  const tokens = {
    input_tokens: usage.input_tokens ?? 0,
    cache_creation_tokens: usage.cache_creation_input_tokens ?? 0,
    cache_read_tokens: usage.cache_read_input_tokens ?? 0,
    output_tokens: usage.output_tokens ?? 0,
  };
  const gross = tokens.input_tokens + tokens.cache_creation_tokens + tokens.cache_read_tokens + tokens.output_tokens;
  const uncached = tokens.input_tokens + tokens.cache_creation_tokens + tokens.output_tokens;
  // The answer is the main agent's last long message; an audit folder's report is graded with it.
  const texts = mainParts.filter((part) => part.type === "text").map((part) => part.text);
  return {
    answer: texts.findLast((text) => text.length > 400) ?? result.result ?? "",
    isError: result.is_error ?? true,
    costUsd: result.total_cost_usd ?? null,
    turns: result.num_turns ?? null,
    tokens: { ...tokens, uncached_tokens: uncached, gross_tokens: gross, total_tokens: gross },
    toolCalls: toolUses.length,
    subagents: toolUses.filter((tool) => tool.name === "Agent" || tool.name === "Task").length,
    skillsFired: toolUses.filter((tool) => tool.name === "Skill").map((tool) => tool.input?.skill),
    auditDirs: extractAuditDirs(rawCommands, resultsText),
    opened: filesNamedOrShown(inputs, resultsText, files, repo),
    lineRanges: filesLineRangesOpened(resultsText, files, repo),
  };
}

function claudeLineRangesOpened(events, files, repo) {
  const parts = events.filter((event) => event.type === "assistant" || event.type === "user").flatMap((event) => event.message?.content ?? []);
  const results = parts.filter((part) => part.type === "tool_result")
    .map((part) => (typeof part.content === "string" ? part.content : (part.content ?? []).map((item) => item.text ?? "").join("\n")))
    .join("\n");
  return filesLineRangesOpened(results, files, repo);
}

// The files any agent saw in a Claude Code transcript, from every tool call and result, subagents' included.
export function claudeFilesOpened(events, files, repo) {
  const parts = events.filter((event) => event.type === "assistant" || event.type === "user").flatMap((event) => event.message?.content ?? []);
  const inputs = parts.filter((part) => part.type === "tool_use").map((part) => JSON.stringify(part.input ?? {}));
  const results = parts.filter((part) => part.type === "tool_result")
    .map((part) => (typeof part.content === "string" ? part.content : (part.content ?? []).map((item) => item.text ?? "").join("\n")))
    .join("\n");
  return filesNamedOrShown(inputs, results, files, repo);
}

// The session files Codex wrote for one run: the main thread's and each subagent's, which share its
// session_id. They're under ~/.codex/sessions/<year>/<month>/<day>/, by local date, so every day folder
// from the run's start to a day after now is searched. Copied into the run's outputs, and left where
// Codex keeps them.
const CODEX_SESSIONS = join(homedir(), ".codex/sessions");
const DAY_MS = 86_400_000;
const dayFolder = (day) => join(CODEX_SESSIONS, String(day.getFullYear()), String(day.getMonth() + 1).padStart(2, "0"), String(day.getDate()).padStart(2, "0"));

export function codexSessions(threadId, started, outDir) {
  if (!threadId) return [];
  const dayDirs = [];
  for (let day = new Date(started); day.getTime() <= Date.now() + DAY_MS; day = new Date(day.getTime() + DAY_MS)) {
    const dir = dayFolder(day);
    if (existsSync(dir) && !dayDirs.includes(dir)) dayDirs.push(dir);
  }
  const sessions = [];
  for (const dir of dayDirs) {
    for (const name of readdirSync(dir).filter((entry) => entry.endsWith(".jsonl"))) {
      const path = join(dir, name);
      if (statSync(path).mtimeMs < started) continue;
      const text = readFileSync(path, "utf8");
      const lines = parseEvents(text);
      const meta = lines.find((line) => line.type === "session_meta")?.payload ?? {};
      if (meta.session_id !== threadId && meta.id !== threadId) continue;
      if (outDir) {
        mkdirSync(outDir, { recursive: true });
        writeFileSync(join(outDir, name), text);
      }
      sessions.push(lines);
    }
  }
  return sessions;
}

// The session files a finished Codex run saved in its outputs.
export function readSessions(dir) {
  return existsSync(dir) ? readdirSync(dir).filter((name) => name.endsWith(".jsonl")).map((name) => parseEvents(readFileSync(join(dir, name), "utf8"))) : [];
}

// Every numeric field, added up across usage records.
const sumUsage = (records) => records.reduce((sum, record) => {
  for (const [key, value] of Object.entries(record)) if (typeof value === "number") sum[key] = (sum[key] ?? 0) + value;
  return sum;
}, {});

// Codex's --json stream and session files, reduced to what runOne records. The stream holds only the main
// thread, so tool calls, tokens and files opened come from the session files, the main stream's alone
// if none were found (then they leave out subagents, and say so in timing.json). Files opened is the same
// upper bound as for Claude Code: named in a tool call, or one of its long lines in a tool's output.
export function codexRun(events, sessions, files, repo) {
  const messages = events.filter((event) => event.type === "item.completed" && event.item?.type === "agent_message").map((event) => event.item.text ?? "");
  const payloads = sessions.flat().map((line) => line.payload ?? {});
  // A subagent's file repeats the context it was forked with, so calls are counted once by id.
  const once = (items) => [...new Map(items.map((p, i) => [p.call_id ?? p.id ?? i, p])).values()];
  const calls = once(payloads.filter((p) => p.type === "function_call" || p.type === "custom_tool_call" || p.type === "local_shell_call"));
  const outputs = once(payloads.filter((p) => p.type === "function_call_output" || p.type === "custom_tool_call_output"));
  const streamCommands = sessions.length ? [] : events.filter((event) => event.type === "item.completed" && event.item?.type === "command_execution").map((event) => event.item);
  const inputs = [
    ...calls.map((p) => `${p.name ?? ""} ${textOf(p.arguments ?? p.input ?? p.action ?? "")}`),
    ...streamCommands.map((item) => textOf(item.command)),
  ];
  const results = [...outputs.map((p) => textOf(p.output)), ...streamCommands.map((item) => item.aggregated_output ?? "")].join("\n");
  // Each thread's file ends with its running total; the main stream's turn totals leave out subagents.
  const totals = sessions
    .map((lines) => lines.findLast((line) => line.payload?.type === "token_count" && line.payload.info?.total_token_usage)?.payload.info.total_token_usage)
    .filter(Boolean);
  const usage = sumUsage(totals.length ? totals : events.filter((event) => event.type === "turn.completed").map((event) => event.usage ?? {}));
  const cached = usage.cached_input_tokens ?? 0;
  const uncachedIn = (usage.input_tokens ?? 0) - cached;
  const cacheCreate = usage.cache_write_input_tokens ?? 0;
  const outputTok = usage.output_tokens ?? 0;
  const gross = (usage.input_tokens ?? 0) + cacheCreate + outputTok;
  const uncached = uncachedIn + cacheCreate + outputTok;
  return {
    // As for Claude Code, the main agent's last long message.
    answer: messages.findLast((text) => text.length > 400) ?? messages.at(-1) ?? "",
    // Not every "error" event ends the turn (a reconnect is one), so a run failed if its turn did.
    isError: events.some((event) => event.type === "turn.failed") || !events.some((event) => event.type === "turn.completed"),
    costUsd: null,
    turns: events.filter((event) => event.type === "turn.completed").length,
    model: payloads.find((p) => p.type === "thread_settings_applied")?.thread_settings?.model ?? null,
    // Codex counts cached input inside input_tokens and reasoning inside output_tokens; split as for Claude Code.
    tokens: {
      input_tokens: uncachedIn,
      cache_creation_tokens: cacheCreate,
      cache_read_tokens: cached,
      output_tokens: outputTok,
      reasoning_tokens: usage.reasoning_output_tokens ?? 0,
      uncached_tokens: uncached,
      gross_tokens: gross,
      total_tokens: gross,
    },
    toolCalls: calls.length || streamCommands.length,
    // One session file per thread: the main one and one per subagent.
    subagents: Math.max(0, sessions.length - 1),
    skillsFired: inputs.some((text) => text.includes("skills/audit-receipts/SKILL.md")) ? ["audit-receipts"] : [],
    auditDirs: extractAuditDirs(inputs, results),
    opened: filesNamedOrShown(inputs, results, files, repo),
    lineRanges: filesLineRangesOpened(results, files, repo),
    sessionFiles: sessions.length,
  };
}

// Every string inside a value, with JSON-encoded strings decoded, so tool arguments and outputs read as text.
export function textOf(value) {
  if (typeof value === "string") {
    if (/^\s*[[{]/.test(value)) {
      try { return textOf(JSON.parse(value)); } catch { return value; }
    }
    return value;
  }
  if (Array.isArray(value)) return value.map(textOf).join("\n");
  if (value && typeof value === "object") return Object.values(value).map(textOf).join("\n");
  return "";
}

// Subagent transcript files Antigravity wrote for one run, resolved from each subagent's log_uri
// (preferring the untruncated sibling transcript_full.jsonl when present). Copied into outputs/sessions/
// so recount and later analysis remain self-contained.
export function agySessions(events, outDir) {
  const seen = new Set();
  const sessions = [];
  const collectUri = (cid, uri) => {
    if (!uri) return;
    const key = cid || uri;
    if (seen.has(key)) return;
    seen.add(key);
    let path;
    try {
      path = uri.startsWith("file://") ? fileURLToPath(uri) : uri;
    } catch {
      return;
    }
    const fullPath = join(dirname(path), "transcript_full.jsonl");
    const chosen = existsSync(fullPath) ? fullPath : path;
    if (!existsSync(chosen)) return;
    const text = readFileSync(chosen, "utf8");
    if (outDir) {
      mkdirSync(outDir, { recursive: true });
      const safeName = String(cid || `sub-${sessions.length + 1}`).replace(/[^a-zA-Z0-9._-]/g, "_");
      writeFileSync(join(outDir, `${safeName}.jsonl`), text);
    }
    const parsed = parseEvents(text);
    sessions.push(parsed);
    // Recursively follow nested subagent log_uri links if any subagent delegated further.
    for (const line of parsed) {
      const subs = [
        ...(line.subagent_info?.subagents ?? []),
        ...(line.step_update?.subagent_info?.subagents ?? []),
      ];
      for (const nested of subs) {
        collectUri(nested.conversation_id, nested.log_uri);
      }
    }
  };
  for (const event of events) {
    if (event.event !== "step_update") continue;
    const su = event.step_update;
    if (su?.step_type !== "subagent") continue;
    for (const sub of su.subagent_info?.subagents ?? []) {
      collectUri(sub.conversation_id, sub.log_uri);
    }
  }
  return sessions;
}

// Antigravity (agy) stream-json (+ subagent session transcripts), reduced to what runOne records
// (plus external --out audit dirs detected in commands).
export function agyRun(events, files, repo, sessions = []) {
  const init = events.find((e) => e.event === "init")?.init ?? {};
  const result = events.findLast((e) => e.event === "result")?.result ?? {};
  const doneSteps = events.filter((e) => e.event === "step_update" && e.step_update?.state === "DONE").map((e) => e.step_update);
  const toolSteps = doneSteps.filter((s) => s.step_type === "tool" || s.step_type === "subagent");
  const subLines = sessions.flat();
  const subToolCalls = subLines.flatMap((line) => (line.type === "PLANNER_RESPONSE" && Array.isArray(line.tool_calls) ? line.tool_calls : []));
  const subOutputs = subLines.filter((line) => line.type === "GENERIC" && typeof line.content === "string").map((line) => line.content);
  const inputs = [
    ...toolSteps.map((s) => JSON.stringify(s.tool_info?.parameters ?? s.subagent_info ?? {})),
    ...subToolCalls.map((tc) => `${tc.name ?? ""} ${textOf(tc.args ?? {})}`),
  ];
  const results = [
    ...toolSteps.map((s) => String(s.tool_info?.output ?? "")),
    ...subOutputs,
  ].join("\n");
  const subagents = doneSteps
    .filter((s) => s.step_type === "subagent" && s.tool_name === "invoke_subagent")
    .reduce((sum, s) => sum + (s.subagent_info?.subagents?.length ?? 1), 0);
  const skillsFired = [...new Set(
    toolSteps
      .map((s) => String(s.tool_info?.parameters?.Path ?? s.tool_info?.parameters?.AbsolutePath ?? ""))
      .map((p) => p.match(/\/skills\/([^/]+)\/SKILL\.md$/)?.[1])
      .filter(Boolean),
  )];
  const rawCommands = [
    ...toolSteps.map((s) => textOf(s.tool_info?.parameters ?? {})),
    ...subToolCalls.map((tc) => textOf(tc.args ?? {})),
  ];
  const auditDirs = extractAuditDirs(rawCommands, results);
  const usage = result.usage ?? {};
  const subUsage = subLines.reduce(
    (acc, line) => {
      if (line.type !== "PLANNER_RESPONSE") return acc;
      acc.input += line.input_tokens ?? 0;
      acc.cache += line.cache_read_tokens ?? 0;
      acc.output += line.output_tokens ?? 0;
      acc.thinking += line.thinking_tokens ?? 0;
      return acc;
    },
    { input: 0, cache: 0, output: 0, thinking: 0 },
  );
  const inputTokens = (usage.input_tokens ?? 0) + subUsage.input;
  const cacheReadTokens = (usage.cache_read_tokens ?? 0) + subUsage.cache;
  const outputTokens = (usage.output_tokens ?? 0) + subUsage.output;
  const thinkingTokens = (usage.thinking_tokens ?? 0) + subUsage.thinking;
  const uncachedTokens = inputTokens + outputTokens + thinkingTokens;
  const grossTokens = inputTokens + cacheReadTokens + outputTokens + thinkingTokens;
  return {
    answer: result.response ?? "",
    isError: result.status !== "SUCCESS",
    costUsd: null,
    turns: result.num_turns ?? null,
    model: init.model ?? null,
    tokens: {
      input_tokens: inputTokens,
      cache_creation_tokens: 0,
      cache_read_tokens: cacheReadTokens,
      output_tokens: outputTokens,
      thinking_tokens: thinkingTokens,
      uncached_tokens: uncachedTokens,
      gross_tokens: grossTokens,
      total_tokens: grossTokens,
    },
    toolCalls: toolSteps.length + subToolCalls.length,
    subagents,
    skillsFired,
    auditDirs,
    opened: filesNamedOrShown(inputs, results, files, repo),
    lineRanges: filesLineRangesOpened(results, files, repo),
    sessionFiles: sessions.length,
  };
}
