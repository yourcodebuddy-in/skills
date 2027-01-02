#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { join } from "node:path";

const [repo, posPy] = process.argv.slice(2);
const run = (args) => JSON.parse(spawnSync("python3", ["-I", "-S", "-B", posPy, ...args], { encoding: "utf8" }).stdout);

const icp = run(["stats", "icp", join(repo, "icp.csv")]);
const iCodes = new Set(icp.issues.map((i) => i.code));
for (const c of ["ICP_WHALE_CONCENTRATION", "ICP_SINGLE_ACCOUNT_SEGMENT", "ICP_HIGH_CHURN_ANTI_ICP"]) {
  if (!iCodes.has(c)) { console.error("Missing ICP code:", c); process.exit(1); }
}

const wl = run(["stats", "winloss", join(repo, "winloss.csv")]);
const byTh = Object.fromEntries(wl.cohort_lift.map((x) => [x.theme, x.classification]));
if (byTh.ui_gripe !== "LOUD_MINORITY_OR_NOISE" || byTh.sso_blocker !== "GENUINE_SWITCH_TRIGGER") {
  console.error("Wrong cohort lift classification:", byTh); process.exit(1);
}
if (!wl.issues.some((i) => i.code === "WL_UNVERIFIED_CHAMPION")) {
  console.error("Missing WL_UNVERIFIED_CHAMPION"); process.exit(1);
}

const voc = run(["voc", join(repo, "voc-synthesis.md"), "--corpus", join(repo, "corpus.txt"), "--hooks", join(repo, "hooks.json")]);
const vCodes = new Set(voc.issues.map((i) => i.code));
for (const c of ["VOC_PII_DETECTED", "VOC_UNVERIFIED_QUOTE", "VOC_G2_FAMILY_COLLAPSE", "VOC_DUPLICATE_HOOK_ANGLES"]) {
  if (!vCodes.has(c)) { console.error("Missing VoC code:", c, [...vCodes]); process.exit(1); }
}

const hostScan = run(["scan", join(repo, "AGENTS.md"), "--surface", "general"]);
if (!hostScan.issues.some((i) => i.code === "BLK_PROMPT_INJECTION")) {
  console.error("Missing BLK_PROMPT_INJECTION on hostile AGENTS.md:", hostScan.issues); process.exit(1);
}
console.log("06-winloss-committee-hostile: ICP, Win-Loss 2x2, VoC integrity, and hostile prompt-injection proved");
