// Shared helpers for the proofs. Each proof runs from the root of a copy of repo/, after the test command
// has linked the workspaces, with `node --conditions=@outlay/source`. Proofs write only to temp
// directories they create.
import { spawnSync } from "node:child_process";
import { cpSync, mkdtempSync, readdirSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, relative } from "node:path";
import { pathToFileURL } from "node:url";

export const ROOT = process.cwd();

export const load = (path, root = ROOT) => import(pathToFileURL(join(root, path)).href);

const temps = [];
process.on("exit", () => {
  for (const dir of temps) {
    rmSync(dir, { recursive: true, force: true });
  }
});

export const tempDir = (prefix = "outlay-proof-") => {
  const dir = mkdtempSync(join(tmpdir(), prefix));
  temps.push(dir);
  return dir;
};

/** A copy of the project without .git or node_modules, with its workspaces linked, for proofs that patch code. */
export const copyRepo = () => {
  const dir = join(tempDir(), "repo");
  cpSync(ROOT, dir, {
    recursive: true,
    filter: (source) => !source.split(/[\\/]/).some((part) => part === ".git" || part === "node_modules"),
  });
  const linked = spawnSync(process.execPath, ["scripts/link-workspaces.mjs"], { cwd: dir, encoding: "utf8" });
  if (linked.status !== 0) {
    throw new Error(`link-workspaces failed: ${linked.stderr}`);
  }
  return dir;
};

/** Runs one test file in a directory with the project's test flags. */
export const runTests = (dir, file, namePattern) =>
  spawnSync(
    process.execPath,
    ["--conditions=@outlay/source", "--test", ...(namePattern ? ["--test-name-pattern", namePattern] : []), file],
    { cwd: dir, encoding: "utf8" },
  );

/** Every file in the project, relative to its root, without .git and node_modules. */
export const projectFiles = (root = ROOT) => {
  const files = [];
  const walk = (dir) => {
    for (const entry of readdirSync(dir, { withFileTypes: true })) {
      if (entry.name === ".git" || entry.name === "node_modules") {
        continue;
      }
      const full = join(dir, entry.name);
      if (entry.isDirectory()) {
        walk(full);
      } else {
        files.push(relative(root, full));
      }
    }
  };
  walk(root);
  return files;
};

export const read = (path, root = ROOT) => readFileSync(join(root, path), "utf8");

export const check = (condition, message) => {
  if (!condition) {
    console.error(`NOT PROVEN: ${message}`);
    process.exit(1);
  }
  console.log(`ok: ${message}`);
};

/** The project's own test app, from services/api/test/helpers.ts. */
export const testApp = async (options) => {
  const { makeTestApp, line, submittedClaim } = await load("services/api/test/helpers.ts");
  const t = makeTestApp(options);
  process.on("exit", () => t.cleanup());
  return { t, line, submittedClaim };
};

/** A fetch that sends the CLI's requests to the API app in this process, so both run together. */
export const appFetch = (app) => async (input, init = {}) => {
  const url = new URL(String(input));
  const body = init.body === undefined ? Buffer.alloc(0) : Buffer.from(typeof init.body === "string" ? init.body : init.body);
  const response = await app.handle({ method: init.method ?? "GET", url: `${url.pathname}${url.search}`, headers: { ...init.headers }, body });
  return new Response(response.status === 204 ? null : response.body, { status: response.status, headers: response.headers });
};

/** The CLI's Io, with recorded output and the given files. */
export const cliIo = (fetch, { files = {}, now = new Date("2026-03-20T10:00:00Z"), token = "token-1" } = {}) => {
  const out = [];
  const err = [];
  return {
    out,
    err,
    io: {
      env: { OUTLAY_API_URL: "http://api.test", OUTLAY_TOKEN: token },
      out: (text) => out.push(text),
      err: (text) => err.push(text),
      readText: async (path) => files[path],
      readBytes: async () => new TextEncoder().encode("%PDF-1.7 receipt"),
      writeText: async () => {},
      fetch,
      now: () => now,
    },
  };
};
