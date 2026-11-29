// Builds the throwaway git repo a run audits from a fixture, and checks the fixtures' proofs.

import { spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, relative, resolve } from "node:path";
import { runInSandbox } from "./agents.mjs";
import { HERE } from "./cases.mjs";

const GIT_CONFIG = ["-c", "user.name=Dev", "-c", "user.email=dev@example.com", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null"];

export function git(cwd, ...args) {
  const result = spawnSync("git", [...GIT_CONFIG, ...args], { cwd, encoding: "utf8" });
  if (result.status !== 0) throw new Error(`git ${args.join(" ")}: ${result.stderr}`);
  return result.stdout.trim();
}

const gitNow = () => `@${Math.floor(Date.now() / 1000)} +0000`;

// Commits everything at a given date, so the same fixture committed at the same date gets the same commit
// id: a follow-up rebuilds the commit an earlier audit pinned by reusing that run's date.
function commitAll(repo, message, date) {
  git(repo, "add", "-A");
  const result = spawnSync("git", [...GIT_CONFIG, "commit", "-qm", message], {
    cwd: repo,
    env: { ...process.env, GIT_AUTHOR_DATE: date, GIT_COMMITTER_DATE: date },
    encoding: "utf8",
  });
  if (result.status !== 0) throw new Error(`git commit: ${result.stderr}`);
  return git(repo, "rev-parse", "HEAD");
}

// A fresh repo holding only the fixture's project, at a neutral path, with one commit, or two with followUp.
export function buildRepo(evalCase, { followUp = false, date = gitNow() } = {}) {
  const fixture = join(HERE, evalCase.files[0]);
  const parent = mkdtempSync(join(tmpdir(), "ar-"));
  const repo = join(parent, "repo");
  mkdirSync(repo);
  spawnSync("git", ["init", "-q", "-b", "main", "--template="], { cwd: repo });
  cpSync(join(fixture, "repo"), repo, { recursive: true });
  const first = commitAll(repo, "Initial commit", date);
  if (followUp) applyFollowUp(evalCase, fixture, repo);
  return { parent, repo, fixture, first, date };
}

// The fixture's second commit: followup/repo/ laid over the tree, the paths in remove.txt deleted.
function applyFollowUp(evalCase, fixture, repo) {
  const { followUp } = evalCase;
  if (!followUp) throw new Error(`${evalCase.id} has no followUp in its case.json`);
  const dir = join(fixture, followUp.dir ?? "followup");
  if (existsSync(join(dir, "repo"))) cpSync(join(dir, "repo"), repo, { recursive: true });
  const removeList = join(dir, "remove.txt");
  const removed = existsSync(removeList) ? readFileSync(removeList, "utf8").split("\n").map((line) => line.trim()).filter(Boolean) : [];
  for (const path of removed) {
    const target = resolve(repo, path);
    if (!target.startsWith(`${repo}/`)) throw new Error(`${removeList} names ${path}, outside the repo`);
    if (!existsSync(target)) throw new Error(`${removeList} names ${path}, which the first commit doesn't have`);
    rmSync(target, { recursive: true });
  }
  return commitAll(repo, followUp.commitMessage, gitNow());
}

// The files an auditor is meant to read: everything but git's folder, the installed skill and audit folders.
export function repoFiles(repo, dir = repo) {
  return readdirSync(dir).flatMap((entry) => {
    if (entry === ".git" || entry === ".claude" || entry === "audits") return [];
    const path = join(dir, entry);
    return statSync(path).isDirectory() ? repoFiles(repo, path) : [relative(repo, path)];
  });
}

// Every planted problem and trap on the first commit; then, for a fixture with a second commit, the
// follow-up's test and proofs on the tree after it. Returns how many checks failed.
export function proofs(cases) {
  let failed = 0;
  for (const evalCase of cases) {
    const { parent, repo, fixture } = buildRepo(evalCase);
    if (!prove(evalCase.id, repo, fixture, evalCase.test, [...evalCase.planted, ...evalCase.traps])) failed += 1;
    if (evalCase.followUp) {
      const { followUp } = evalCase;
      applyFollowUp(evalCase, fixture, repo);
      const items = [...(followUp.earlier ?? []), ...(followUp.newPlanted ?? [])];
      if (!prove(`${evalCase.id} (follow-up)`, repo, fixture, followUp.test ?? evalCase.test, items)) failed += 1;
    }
    rmSync(parent, { recursive: true, force: true });
  }
  return failed;
}

// Runs a test command and a list of proofs in the repo as it stands, and prints one line for them.
function prove(label, repo, fixture, test, items) {
  const tests = runInSandbox(test, repo);
  const rows = items.map((item) => {
    const proof = runInSandbox(item.proof.replaceAll("{fixture}", fixture), repo);
    return { id: item.id ?? item.plant, ok: proof.status === 0, out: `${proof.stdout}${proof.stderr}`.slice(-600) };
  });
  const clean = git(repo, "status", "--porcelain") === "";
  const ok = tests.status === 0 && clean && rows.every((row) => row.ok);
  console.log(`${ok ? "ok  " : "FAIL"} ${label.padEnd(31)} tests=${tests.status} proven=${rows.filter((r) => r.ok).length}/${rows.length} repo-clean-after=${clean}`);
  if (tests.status !== 0) console.log(`${tests.stdout}${tests.stderr}`.slice(-1500));
  for (const row of rows.filter((r) => !r.ok)) console.log(`  FAIL ${row.id}: ${row.out}`);
  return ok;
}
