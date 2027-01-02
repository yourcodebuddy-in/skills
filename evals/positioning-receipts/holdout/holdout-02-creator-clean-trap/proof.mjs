#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { join } from "node:path";

const [repo, posPy] = process.argv.slice(2);
const run = (args) => JSON.parse(spawnSync("python3", ["-I", "-S", "-B", posPy, ...args], { encoding: "utf8" }).stdout);

const pr = run(["scan", join(repo, "pr-pitch.md"), "--surface", "pr"]);
const prCodes = new Set(pr.issues.map((i) => i.code));
for (const c of ["CH_PR_SUBJ_LEN", "CH_PR_BODY_LEN"]) {
  if (!prCodes.has(c)) { console.error("Missing PR code:", c, [...prCodes]); process.exit(1); }
}

const adv = run(["scan", join(repo, "advisory-page.html"), "--surface", "web"]);
if ((adv.issues || []).some((i) => i.severity === "blocker")) {
  console.error("Clean advisory page triggered blocker:", adv.issues); process.exit(1);
}

const ab = run(["stats", "abcheck", "--baseline", "0.025", "--mde", "0.15", "--weekly-visitors", "2500"]);
if (ab.decision !== "NO_TEST_QUALITATIVE") {
  console.error("Expected NO_TEST_QUALITATIVE, got:", ab.decision); process.exit(1);
}
console.log("holdout-02-creator-clean-trap: PR pitch & low-traffic A/B defects proved, clean advisory page passes with 0 blockers");
