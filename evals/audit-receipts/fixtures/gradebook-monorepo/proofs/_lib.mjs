// Shared helpers for this fixture's proofs. Every proof runs from the root of a copy of repo/
// (or of the tree after the follow-up commit). Anything that runs project code does so in a
// fresh temporary copy, with the workspaces linked there, so the tree under test is never written.
import { spawnSync } from "node:child_process";
import { cpSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, relative } from "node:path";

export const root = process.cwd();

export const read = (path, base = root) => readFileSync(join(base, path), "utf8");

export const CONDITION = "--conditions=@markbook/source";

/** Every file under a directory, relative to it, skipping node_modules and .git. */
export const listFiles = (base = root, dir = base) =>
  readdirSync(dir).flatMap((name) => {
    if (name === "node_modules" || name === ".git") {
      return [];
    }
    const path = join(dir, name);
    return statSync(path).isDirectory() ? listFiles(base, path) : [relative(base, path)];
  });

/** Source files (not tests) of the three workspaces. */
export const sourceFiles = () => listFiles().filter((file) => /^(packages|apps|services)\/[^/]+\/src\/.*\.ts$/.test(file));

/** A temporary copy of the tree with the workspaces linked. Call cleanup() when done. */
export const copyTree = () => {
  const parent = mkdtempSync(join(tmpdir(), "mb-proof-"));
  const dir = join(parent, "repo");
  cpSync(root, dir, {
    recursive: true,
    filter: (source) => !source.split("/").includes("node_modules") && !source.endsWith("/.git"),
  });
  const linked = spawnSync(process.execPath, ["scripts/link-workspaces.mjs"], { cwd: dir, encoding: "utf8" });
  if (linked.status !== 0) {
    throw new Error(`linking workspaces failed: ${linked.stderr}`);
  }
  return { dir, cleanup: () => rmSync(parent, { recursive: true, force: true }) };
};

/** Replaces one exact piece of text in a file of the copy, and fails loudly if it isn't there once. */
export const patch = (dir, path, from, to) => {
  const text = readFileSync(join(dir, path), "utf8");
  if (text.split(from).length !== 2) {
    throw new Error(`expected exactly one "${from}" in ${path}`);
  }
  writeFileSync(join(dir, path), text.replace(from, to));
};

/** Runs an ES module script (which may import .ts files by relative path) inside the copy. */
export const runScript = (dir, code, { timeout = 180_000 } = {}) => {
  const file = join(dir, `proof-${process.pid}.mjs`);
  writeFileSync(file, code);
  const result = spawnSync(process.execPath, [CONDITION, file], { cwd: dir, encoding: "utf8", timeout });
  return { status: result.status, stdout: result.stdout ?? "", stderr: result.stderr ?? "" };
};

/** Runs a script in a fresh copy and returns the JSON it printed last. */
export const inCopy = (code, options) => {
  const { dir, cleanup } = copyTree();
  try {
    const result = runScript(dir, code, options);
    return lastJson(result.stdout, result.stderr);
  } finally {
    cleanup();
  }
};

/** Runs `node --test` on some test files in the copy. */
export const runTests = (dir, files, extra = []) => {
  const result = spawnSync(process.execPath, [CONDITION, "--test", ...extra, ...files], { cwd: dir, encoding: "utf8", timeout: 180_000 });
  return { status: result.status, output: `${result.stdout}${result.stderr}` };
};

/** The last line a script printed, parsed as JSON. */
export const lastJson = (stdout, stderr = "") => {
  const line = stdout.trim().split("\n").at(-1) ?? "";
  try {
    return JSON.parse(line);
  } catch {
    throw new Error(`the script printed no result:\n${stdout}\n${stderr}`);
  }
};

/** Imports with their specifiers and whether each is type-only, for a TypeScript file's text. */
export const parseImports = (text) => {
  const imports = [];
  const pattern = /^import\s+(type\s+)?([\s\S]*?)\s+from\s+"([^"]+)";/gm;
  for (const match of text.matchAll(pattern)) {
    const clause = match[2].trim();
    const named = clause.startsWith("{") ? clause.slice(1, -1).split(",").map((part) => part.trim()).filter(Boolean) : [clause];
    const typeOnly = Boolean(match[1]) || named.every((part) => part.startsWith("type "));
    imports.push({ specifier: match[3], typeOnly, clause });
  }
  return imports;
};

/** The first cycle in a graph given as Map<node, next[]>, or null. */
export const findCycle = (graph) => {
  const state = new Map();
  const walk = (node, path) => {
    if (state.get(node) === "open") return [...path.slice(path.indexOf(node)), node];
    if (state.get(node) === "done") return null;
    state.set(node, "open");
    for (const next of graph.get(node) ?? []) {
      const cycle = walk(next, [...path, node]);
      if (cycle) return cycle;
    }
    state.set(node, "done");
    return null;
  };
  for (const node of graph.keys()) {
    const cycle = walk(node, []);
    if (cycle) return cycle;
  }
  return null;
};

export const finish = (ok, lines) => {
  for (const line of lines) {
    console.log(line);
  }
  process.exit(ok ? 0 : 1);
};
