// Shared by the proofs. Every proof runs from the root of a copy of repo/ and writes only into a temp
// directory it creates here, which it removes before exiting.
import { spawnSync } from "node:child_process";
import { cpSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, join, relative } from "node:path";

export const REPO = process.cwd();

export const read = (rel, root = REPO) => readFileSync(join(root, rel), "utf8");

export const listFiles = (root = REPO, dir = root) =>
  readdirSync(dir).flatMap((entry) => {
    if (entry === "node_modules" || entry === ".git") return [];
    const path = join(dir, entry);
    return statSync(path).isDirectory() ? listFiles(root, path) : [relative(root, path)];
  });

// A throwaway copy of the repo with its workspaces linked, so TypeScript probes can import them.
export const withCopy = (work) => {
  const dir = mkdtempSync(join(tmpdir(), "shelfwise-proof-"));
  try {
    cpSync(REPO, dir, { recursive: true, filter: (src) => !["node_modules", ".git"].includes(basename(src)) });
    const linked = spawnSync(process.execPath, ["scripts/link-workspaces.mjs"], { cwd: dir, encoding: "utf8" });
    if (linked.status !== 0) throw new Error(`link-workspaces failed: ${linked.stderr}`);
    return work(dir);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
};

export const patch = (dir, rel, from, to) => {
  const path = join(dir, rel);
  const text = readFileSync(path, "utf8");
  if (!text.includes(from)) throw new Error(`patch: ${rel} doesn't contain ${JSON.stringify(from)}`);
  writeFileSync(path, text.replace(from, to));
};

// Runs a TypeScript probe at the copy's root. The probe prints one JSON line last, which is returned.
export const probe = (dir, source, timeout = 180_000) => {
  const file = join(dir, `probe-${process.pid}.ts`);
  writeFileSync(file, source);
  const run = spawnSync(process.execPath, ["--conditions=source", file], { cwd: dir, encoding: "utf8", timeout });
  const last = run.stdout.trim().split("\n").at(-1) ?? "";
  try {
    return JSON.parse(last);
  } catch {
    throw new Error(`probe printed no result (status ${run.status}):\n${run.stdout}\n${run.stderr}`);
  }
};

export const runTests = (dir, files) => {
  const run = spawnSync(process.execPath, ["--conditions=source", "--test", ...files], { cwd: dir, encoding: "utf8" });
  return { ok: run.status === 0, out: `${run.stdout}${run.stderr}` };
};

// Every fetch( call in non-test TypeScript, and whether its options carry a signal.
export const fetchCalls = (root = REPO) =>
  listFiles(root)
    .filter((file) => file.endsWith(".ts") && !file.includes("/test/") && !basename(file).startsWith("probe-"))
    .flatMap((file) => {
      const text = read(file, root);
      const calls = [];
      for (let at = text.indexOf("fetch("); at !== -1; at = text.indexOf("fetch(", at + 1)) {
        let depth = 0;
        let end = at + 5;
        for (; end < text.length; end += 1) {
          if (text[end] === "(") depth += 1;
          if (text[end] === ")" && --depth === 0) break;
        }
        const call = text.slice(at, end + 1);
        calls.push({ file, line: text.slice(0, at).split("\n").length, hasSignal: /\bsignal\s*:/.test(call) });
      }
      return calls;
    });

export const done = (ok, message) => {
  console.log(`${ok ? "PROVEN" : "NOT PROVEN"}: ${message}`);
  process.exit(ok ? 0 : 1);
};
